"""Makes the media the servers are tested with: three films to play, and libraries of many small videos.

Runs in the load generator's container, and writes to a volume that the
servers read. Everything is made once and kept for later runs."""

import fcntl
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

MEDIA = "/media"
PARTS = f"{MEDIA}/.parts"
FILMS = f"{MEDIA}/films"
MADE_AS = 3
"""Goes up when what is made changes, so that older media isn't taken for it."""

BLENDER = "https://download.blender.org/demo/movies"
SOURCES = {
    # Tears of Steel and Big Buck Bunny, (CC) Blender Foundation, CC BY 3.0.
    "hd": (f"{BLENDER}/ToS/tears_of_steel_1080p.mov.zip", "tears_of_steel_1080p.mov"),
    "uhd": (f"{BLENDER}/BBB/bbb_sunflower_2160p_30fps_normal.mp4.zip", "bbb_sunflower_2160p_30fps_normal.mp4"),
}

HDR10 = ("hdr10=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:"
         "master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1):max-cll=1000,400")
TO_HDR = ("setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,"
          "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=2020:t=smpte2084:m=2020_ncl:r=tv,format=yuv420p10le")
HDR_TAGS = ("-color_primaries", "bt2020", "-color_trc", "smpte2084", "-colorspace", "bt2020nc")


def say(*words):
    print(*words, file=sys.stderr, flush=True)


def ffmpeg(*arguments):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *map(str, arguments)], check=True,
                   env={**os.environ, "SVT_LOG": "1"})


def once(path, make):
    """Makes `path` where it isn't there, under another name until it is whole."""
    if not os.path.exists(path):
        folder, name = os.path.split(path)
        os.makedirs(folder, exist_ok=True)
        part = f"{folder}/.making-{name}"
        make(part)
        os.rename(part, path)
    return path


# The films

HD_PIECE, UHD_PIECE = 45, 5


def download(which):
    url, name = SOURCES[which]

    def get(part):
        say(f"  downloading {url}")
        with urllib.request.urlopen(url, timeout=60) as answer, open(f"{part}.zip", "wb") as file:
            shutil.copyfileobj(answer, file, 1 << 20)
        with zipfile.ZipFile(f"{part}.zip") as archive, archive.open(name) as film, open(part, "wb") as file:
            shutil.copyfileobj(film, file, 1 << 20)
        os.remove(f"{part}.zip")

    return once(f"{PARTS}/source/{name}", get)


def film_parts(source):
    """Encodes short pieces of film and their sounds, which the films repeat. The pictures move and are detailed,
    as a transcoder's speed and quality depend on both."""
    parts = f"{PARTS}/film-{source}-{MADE_AS}"
    if source == "blender":
        with ThreadPoolExecutor() as pool:
            hd, uhd = pool.map(download, ("hd", "uhd"))
        hd_inputs = [("-ss", at, "-t", HD_PIECE, "-i", hd) for at in (130, 400)]
        uhd_inputs = [("-ss", at, "-t", UHD_PIECE, "-i", uhd) for at in (60, 170, 290, 380)]
        sound = ("-ss", 130, "-t", 90, "-i", hd, "-map", "0:a:0")
        crop, to_hdr = "scale=-2:1080,crop=1920:1080", TO_HDR
    else:
        def made(size, rate, seconds, seed):
            return ("-f", "lavfi", "-i", f"testsrc2=s={size}:r={rate}:d={seconds},rotate=a=t/{seed}:ow=iw:oh=ih,"
                    f"noise=alls=8:allf=t:all_seed={seed},format=yuv420p")
        hd_inputs = [made("1920x1080", 24, HD_PIECE, seed) for seed in (6, 9)]
        uhd_inputs = [made("3840x2160", 30, UHD_PIECE, seed) for seed in (5, 7, 9, 12)]
        sound = ("-f", "lavfi", "-i", "anoisesrc=r=48000:a=0.1:d=90,aformat=channel_layouts=5.1")
        crop, to_hdr = "null", "format=yuv420p10le"

    jobs = {
        "stereo.m4a": (*sound, "-c:a", "aac", "-b:a", "192k", "-ac", 2, "-f", "mp4"),
        "surround.mka": (*sound, "-c:a", "ac3", "-b:a", "640k", "-ac", 6, "-f", "matroska"),
    }
    for number, source_of in enumerate(hd_inputs):
        jobs[f"hd{number}.mkv"] = (
            *source_of, "-map", "0:v:0", "-an", "-vf", crop, "-c:v", "libx264", "-preset", "fast", "-profile:v", "high",
            "-b:v", "8M", "-maxrate", "14M", "-bufsize", "20M", "-g", 96, "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-f", "matroska")
    for number, source_of in enumerate(uhd_inputs):
        jobs[f"uhd{number}.mkv"] = (
            *source_of, "-map", "0:v:0", "-an", "-vf", to_hdr, "-c:v", "libx265", "-preset", "superfast",
            "-b:v", "20M", "-x265-params", f"log-level=error:{HDR10}", *HDR_TAGS, "-f", "matroska")
    encode(parts, jobs)
    return parts


def encode(folder, jobs):
    """Makes each file of `jobs` by its FFmpeg arguments, a few at a time."""
    with ThreadPoolExecutor(4) as pool:
        for job in [pool.submit(once, f"{folder}/{name}", lambda part, said=said: ffmpeg(*said, part))
                    for name, said in jobs.items()]:
            job.result()


def films(source, minutes):
    """Bench Alpha and Bench Bravo, of `minutes`, and Bench Charlie, in 4K HDR10, of half as many."""
    parts = film_parts(source)
    folder = films_folder(source, minutes)

    def join(title, year, videos, length, sound, seconds, extension, *options):
        def make(part):
            lists = []
            for files, lasts in ((videos, length), ([sound], 90)):
                lists.append(f"{part}.{len(lists)}.txt")
                with open(lists[-1], "w") as file:
                    file.writelines(f"file '{parts}/{name}'\n" for name in files * (seconds // lasts + 1))
            ffmpeg("-f", "concat", "-safe", 0, "-i", lists[0], "-f", "concat", "-safe", 0, "-i", lists[1],
                   "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", seconds, *options, part)
            for path in lists:
                os.remove(path)
        name = f"{title} ({year})"
        once(f"{folder}/{name}/{name}.{extension}", make)

    hd = [f"hd{number}.mkv" for number in range(2)], 2 * HD_PIECE
    uhd = [f"uhd{number}.mkv" for number in range(4)], 4 * UHD_PIECE
    join("Bench Alpha", 2012, *hd, "stereo.m4a", minutes * 60, "mp4", "-movflags", "+faststart", "-f", "mp4")
    join("Bench Bravo", 2013, *hd, "surround.mka", minutes * 60, "mkv", "-f", "matroska")
    join("Bench Charlie", 2014, *uhd, "surround.mka", minutes * 30, "mkv", "-f", "matroska")
    return folder


def films_folder(source, minutes):
    return f"{FILMS}/{source}-{minutes}-{MADE_AS}"


def warm_up_folder():
    return f"{MEDIA}/warm-up-{MADE_AS}"


# The libraries

CLIP = 20
"""How long a library's videos are, in seconds: a scan reads a file's start and end, whatever is between them."""

KINDS = {
    "mkv-h264-aac": ("h264", ["aac"], []),
    "mkv-h264-ac3": ("h264", ["ac3"], ["en"]),
    "mkv-h264-eac3": ("h264", ["eac3"], ["en", "fr"]),
    "mkv-h264-dts": ("h264", ["dts", "ac3"], ["en"]),
    "mkv-h264-flac": ("h264", ["flac"], ["en"]),
    "mkv-hevc-aac": ("hevc", ["aac"], ["en"]),
    "mkv-hdr-eac3": ("hdr", ["eac3"], ["en"]),
    "mkv-hdr-truehd": ("hdr", ["truehd", "ac3"], ["en"]),
    "mkv-av1-opus": ("av1", ["opus"], ["en"]),
    "mp4-h264-aac": ("h264", ["aac"], []),
    "mp4-h264-eac3": ("h264", ["eac3"], []),
    "mp4-hevc-aac": ("hevc", ["aac"], []),
    "ts-h264-ac3": ("h264", ["ac3"], []),
    "avi-mpeg4-mp3": ("mpeg4", ["mp3"], []),
}
"""What a library can be made of: a container, a video, its sounds and its subtitles."""

SOUNDS = {
    "aac": (2, "aac", "128k"), "ac3": (6, "ac3", "384k"), "eac3": (6, "eac3", "256k"), "dts": (6, "dca", "768k"),
    "flac": (2, "flac", None), "truehd": (6, "truehd", None), "opus": (6, "libopus", "256k"), "mp3": (2, "libmp3lame", "128k"),
}


def extension(kind):
    """ "mkv" of "mkv-h264-aac"."""
    return kind.partition("-")[0]


def library_parts():
    """One small video of each kind, made by the programs that most of their kind are made by, and 40 posters."""
    parts = f"{PARTS}/library-{MADE_AS}"
    os.makedirs(parts, exist_ok=True)

    jobs = {}
    for name, size, *encoder in (
        ("h264", "1920x1080", "-c:v", "libx264", "-preset", "fast", "-crf", 30),
        ("hevc", "1920x1080", "-c:v", "libx265", "-preset", "fast", "-crf", 32, "-x265-params", "log-level=error"),
        ("hdr", "3840x2160", "-vf", "format=yuv420p10le", "-c:v", "libx265", "-preset", "superfast", "-crf", 34,
         "-x265-params", f"log-level=error:{HDR10}", *HDR_TAGS),
        ("av1", "1920x1080", "-c:v", "libsvtav1", "-preset", 8, "-crf", 45),
        ("mpeg4", "720x400", "-c:v", "mpeg4", "-vtag", "XVID", "-q:v", 6, "-bf", 1),
    ):
        source = f"gradients=s={size}:r=24000/1001:d={CLIP}:speed=0.01:seed=7:n=5,format=yuv420p"
        jobs[f"{name}.mkv"] = ("-f", "lavfi", "-i", source, *encoder, "-g", 240, "-f", "matroska")
    for name, (channels, encoder, rate) in SOUNDS.items():
        layout = "stereo" if channels == 2 else "5.1"
        jobs[f"{name}.mka"] = (
            "-f", "lavfi", "-i", f"sine=f=220:r=48000:d={CLIP},aformat=channel_layouts={layout}",
            "-c:a", encoder, "-strict", -2, *(("-b:a", rate) if rate else ()), "-f", "matroska")
    for number in range(40):
        jobs[f"poster{number:02}.jpg"] = (
            # As detailed as real ones, which take a few hundred kB: some servers keep copies of them.
            "-f", "lavfi", "-i", f"gradients=s=250x375:seed={number}:n=8:type={number % 4},noise=alls=12:allf=t,"
            "scale=1000:1500:flags=bicubic,format=yuv420p", "-frames:v", 1, "-q:v", 6, "-f", "mjpeg")
    encode(parts, jobs)
    for language in ("en", "fr"):
        def subtitles(part):
            with open(part, "w") as file:
                for line in range(CLIP // 2):
                    file.write(f"{line + 1}\n00:00:{line * 2:02},000 --> 00:00:{line * 2 + 1:02},500\nLine {line + 1}\n\n")
        once(f"{parts}/{language}.srt", subtitles)

    for kind, (film, sounds, languages) in KINDS.items():
        if extension(kind) == "mkv":
            def make(part):
                command = ["mkvmerge", "-q", "-o", part, f"{parts}/{film}.mkv"]
                for sound in sounds:
                    command += ["--language", "0:en", f"{parts}/{sound}.mka"]
                for language in languages:
                    command += ["--language", f"0:{language}", f"{parts}/{language}.srt"]
                # It ends with 1 where it only had something to remark.
                if subprocess.run(command, stdout=subprocess.DEVNULL).returncode > 1:
                    raise RuntimeError(f"mkvmerge couldn't make {kind}")
        else:
            def make(part):
                tag = ("-tag:v", "hvc1") if film == "hevc" else ()
                how = {"mp4": ("-movflags", "+faststart", "-f", "mp4"), "ts": ("-f", "mpegts"), "avi": ("-f", "avi")}
                ffmpeg("-i", f"{parts}/{film}.mkv", "-i", f"{parts}/{sounds[0]}.mka", "-map", "0:v", "-map", "1:a",
                       "-c", "copy", *tag, *how[extension(kind)], part)
        once(f"{parts}/{kind}.{extension(kind)}", make)
    return parts


FICLONE = 0x40049409


def copy(source, path, tail):
    """A copy of `source` with `tail` after it, which makes it a file of its own: no server can take two of a
    library's files for the same one. Where the disk can, the copies share their space."""
    with open(source, "rb") as original, open(path, "wb") as file:
        try:
            fcntl.ioctl(file, FICLONE, original.fileno())
            file.seek(0, os.SEEK_END)
        except OSError:
            shutil.copyfileobj(original, file, 1 << 20)
        file.write(tail)


def padding(kind, seed):
    """Something that players and servers pass over, with bytes of its own."""
    data = hashlib.sha256(seed.encode()).digest() * 4
    if extension(kind) == "mkv":
        return b"\xec\x40" + bytes([len(data)]) + data
    if extension(kind) == "ts":
        # A packet of the stream that means nothing.
        return b"\x47\x1f\xff\x10" + data.ljust(184, b"\xff")
    if extension(kind) == "avi":
        return b"JUNK" + len(data).to_bytes(4, "little") + data
    return (8 + len(data)).to_bytes(4, "big") + b"free" + data


# Invented, so that none is a real film's.
FIRST = """Amber Ashen Brass Broken Cedar Cobalt Copper Crimson Dusky Ember Fallow Frosted Gilded Hollow Iron Ivory Jade
Lantern Linen Lunar Marble Mossy Northern Obsidian Opal Pale Quiet Russet Saffron Salted Scarlet Silent Silver Slate
Sunken Tidal Umber Velvet Violet Wicker Winter Woven""".split()
SECOND = """Anchor Aviary Bakery Beacon Bridge Canyon Carousel Cartographer Clockmaker Compass Courier Ferry Foundry Garden
Glacier Harbor Hollow Lighthouse Lagoon Library Meadow Mill Monsoon Observatory Orchard Outpost Pavilion Prairie Quarry
Railway Reef Reservoir Signal Station Summit Tannery Theater Thicket Tunnel Vineyard Watchman Weaver""".split()
THIRD = """Aldermoor,Brackwater,Corvale,Dunmere,Eastfold,Farrowgate,Greyhollow,Highmarsh,Kestrel Point,Larkspur,Millbrook,
Nettlefield,Oxbow,Pinehurst,Ravenshill,Stonecross,Thornbury,Westerly,Ashcombe,Birchwater,Coldspring,Deepwell,Elmsworth,
Foxglove,Glasswick,Hartwell,Ironbridge,Juniper Hill,Kingsmoor,Longmeadow,Marrowby,Northgate,Owlcroft,Quillhaven,Rookwood,
Saltmarsh,Timberline,Underhill,Wrenfield,Yarrow""".replace("\n", "").split(",")
SEARCHES = [word.lower() for word in dict.fromkeys(SECOND + FIRST)]
"""Words that are each in some of the titles."""
MOST_TITLES = len(FIRST) * len(SECOND) * len(THIRD)
ADDED = "Aa Added"
"""How the titles begin that are added to a library after its scan: they are the first by title."""


def plan(videos, movies, seasons, episodes):
    """How many movies, shows and episodes a library of `videos` has: whole shows, and movies for the rest."""
    shows = round(videos * (1 - movies) / (seasons * episodes))
    return videos - shows * seasons * episodes, shows


def library_folder(options):
    said = json.dumps([MADE_AS, CLIP, options["videos"], options["movies"], options["seasons"], options["episodes"],
                       sorted(options["mix"].items())])
    return f"{MEDIA}/library-{options['videos']}-{hashlib.sha256(said.encode()).hexdigest()[:8]}"


def library(options):
    folder = library_folder(options)
    if os.path.exists(f"{folder}/.done"):
        return folder
    parts = library_parts()
    os.makedirs(folder, exist_ok=True)
    movies, shows = plan(options["videos"], options["movies"], options["seasons"], options["episodes"])
    chance = random.Random(7)
    titles = [f"The {first} {second} of {third}" for first in FIRST for second in SECOND for third in THIRD]
    chance.shuffle(titles)
    deck = [kind for kind, share in options["mix"].items() for _ in range(share)]
    sizes = {kind: os.path.getsize(f"{parts}/{kind}.{extension(kind)}") for kind in KINDS}
    average = sum(sizes[kind] for kind in deck) / len(deck) + 200_000
    need, free = average * options["videos"], shutil.disk_usage(MEDIA).free
    say(f"  {movies:,} movies and {shows * options['seasons'] * options['episodes']:,} episodes, "
        f"up to {need / 1e9:.1f} GB")
    if need > free * 0.9 and not shares_space(parts, sizes):
        raise RuntimeError(f"The library takes {need / 1e9:.1f} GB and Docker's disk has {free / 1e9:.1f} GB free. "
                           "Ask for fewer videos, or make room.")

    def video(path, kind):
        copy(f"{parts}/{kind}.{extension(kind)}", f"{path}.{extension(kind)}", padding(kind, path))

    def poster(folder, number):
        # After the picture's end, which what reads it passes over.
        copy(f"{parts}/poster{number % 40:02}.jpg", f"{folder}/poster.jpg", f"poster {number}".encode())

    for number in range(movies):
        title = f"{titles[number]} ({chance.randint(1950, 2024)})"
        os.makedirs(f"{folder}/Movies/{title}", exist_ok=True)
        video(f"{folder}/Movies/{title}/{title}", chance.choice(deck))
        poster(f"{folder}/Movies/{title}", number)
    for number in range(shows):
        title = f"{titles[-1 - number]} ({chance.randint(1990, 2024)})"
        for season in range(1, options["seasons"] + 1):
            kind, path = chance.choice(deck), f"{folder}/TV/{title}/Season {season:02}"
            os.makedirs(path, exist_ok=True)
            for episode in range(1, options["episodes"] + 1):
                video(f"{path}/{title} - S{season:02}E{episode:02}", kind)
        poster(f"{folder}/TV/{title}", movies + number)
    open(f"{folder}/.done", "w").close()
    return folder


def warm_up():
    """A library of one video of each kind."""
    parts, folder = library_parts(), warm_up_folder()
    for number, kind in enumerate(KINDS):
        title = f"Warming Up {number:02} (2000)"
        once(f"{folder}/{title}/{title}.{extension(kind)}", lambda part: copy(
            f"{parts}/{kind}.{extension(kind)}", part, padding(kind, title)))
    return folder


def shares_space(parts, sizes):
    path = f"{parts}/.shares"
    try:
        with open(f"{parts}/{next(iter(sizes))}.mkv", "rb") as original, open(path, "wb") as file:
            fcntl.ioctl(file, FICLONE, original.fileno())
        return True
    except OSError:
        return False
    finally:
        os.remove(path)


def remove_added(folder):
    for name in os.listdir(f"{folder}/Movies"):
        if name.startswith(ADDED):
            shutil.rmtree(f"{folder}/Movies/{name}")


def add_titles(folder, count, kind):
    parts = library_parts()
    for number in range(count):
        title = f"{ADDED} {number:02} ({2001 + number % 20})"
        os.makedirs(f"{folder}/Movies/{title}")
        copy(f"{parts}/{kind}.{extension(kind)}", f"{folder}/Movies/{title}/{title}.{extension(kind)}", padding(kind, title))


if __name__ == "__main__":
    what, options = sys.argv[1], json.loads(sys.argv[2])
    try:
        print({"films": lambda: films(**options), "library": lambda: library(options), "warm-up": warm_up}[what]())
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"  The {what} couldn't be made: {error}")
