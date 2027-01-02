"""What is measured: the name, the unit and the meaning of each figure in the results."""

import re
from dataclasses import dataclass

from .player import KINDS


@dataclass(frozen=True)
class Measure:
    section: str
    title: str
    unit: str
    says: str
    more_is_better: bool | None = False
    """`None` where neither is."""
    headline: bool = False
    """Whether it is in the report's overview."""
    short: str = ""
    """Its title where what it is of is said above it already."""


SECTIONS = {
    "Startup": "How long it takes until a server is ready after you start it.",
    "Library": "Adding a library the server has never seen, then scanning it again.",
    "Browsing": "How quickly the server answers when someone opens a page.",
    "Playback": "The wait after you press Play, in a player that supports what a web browser does. Anything else has to be converted first.",
    "Streaming": "Sending a movie without changing the picture: the original file, or the same video with its sound converted.",
    "Transcoding": "Converting the picture on the processor, without a graphics chip. At 1×, a movie is converted exactly as fast as it plays.",
    "Resources": "How much memory, processor and disk each server uses.",
}

MEMORY = "What the server itself holds, without the system's file cache."
CORES = "How many cores were busy on average. More isn't worse if the work is done sooner."
WORK = "Time added up over all cores"

MEASURES = {
    "startup.fresh": Measure("Startup", "First start", "s", "A new server, before anything is set up."),
    "startup.again": Measure("Startup", "Restart, no library yet", "s", "The same server, right after setup."),
    "startup.library": Measure("Startup", "Restart with a library", "s", "The restart you'd see day to day.", headline=True),
    "startup.plays": Measure("Startup", "Restart until a movie plays", "s", "From starting the server to the first picture."),
    "scan.first": Measure("Library", "First title listed", "s", "From the start of the scan."),
    "scan.listed": Measure("Library", "All titles listed", "s", "Every video is listed, but its file may not have been read yet."),
    "scan.done": Measure("Library", "Scan finished", "s", "Every video is listed and read, and the server says it's done.",
                         headline=True),
    "scan.quiet": Measure("Library", "Scan and background work", "s", "The scan, and what the server goes on to do after it."),
    "scan.cpu": Measure("Library", "Processor time for a scan", "cpu s", f"{WORK}, background work included."),
    "rescan.done": Measure("Library", "Rescan, nothing changed", "s", "Scanning the same library again."),
    "rescan.cpu": Measure("Library", "Processor time for a rescan", "cpu s", f"{WORK}, when nothing has changed."),
    "add.read": Measure("Library", "New movies added", "s", "From asking for a scan until a few new movies have been read.", headline=True),
    "browse.home": Measure("Browsing", "Home page", "ms", "Everything that the home page loads."),
    "browse.grid": Measure("Browsing", "First 100 movies", "ms", "The top of the library, sorted by title.", headline=True),
    "browse.grid_deep": Measure("Browsing", "100 movies, far down", "ms", "The same list, 80% of the way down."),
    "browse.detail": Measure("Browsing", "Movie page", "ms", "Details and files of a movie that wasn't opened before.", headline=True),
    "browse.episodes": Measure("Browsing", "Season page", "ms", "All episodes of a season that wasn't opened before."),
    "browse.search": Measure("Browsing", "Search", "ms", "Movies and shows that match a word, with a new word each time."),
    "posters.first": Measure("Browsing", "Posters, first time", "ms", "A screen full of posters that weren't requested before."),
    "posters.again": Measure("Browsing", "Posters, second time", "ms", "The same posters again."),
    "busy.grid": Measure("Browsing", "First 100 movies, while transcoding", "ms", "While the server transcodes two movies.", short="First 100 movies"),
    "busy.detail": Measure("Browsing", "Movie page, while transcoding", "ms", "While the server transcodes two movies.", short="Movie page"),
    "load.grid": Measure("Browsing", "Movie lists per second", "per s", "100 movies each, requested over many connections at once.", True),
    "load.detail": Measure("Browsing", "Movie pages per second", "per s", "Requested over many connections at once.", True),
    "load.cpu.grid": Measure("Browsing", "Processor time for 1,000 movie lists", "cpu s", f"{WORK}."),
    "load.cpu.detail": Measure("Browsing", "Processor time for 1,000 movie pages", "cpu s", f"{WORK}."),
    "direct.rate": Measure("Streaming", "Original file: total speed", "bytes/s", "All viewers together, each downloading as fast as possible.", True,
                           short="Total speed"),
    "direct.cpu": Measure("Streaming", "Original file: processor time per GB", "cpu s", f"{WORK}, for each GB sent.", short="Processor time per GB"),
    "quality.transcode": Measure("Transcoding", "Picture quality at 720p", "VMAF", "VMAF of one stream. 100 looks the same as the original.", True,
                                 headline=True),
    "quality.low": Measure("Transcoding", "Picture quality, weakest moments", "VMAF", "The VMAF that 95% of the frames are above.", True),
    "idle.memory": Measure("Resources", "Memory at rest", "bytes", MEMORY, headline=True),
    "scan.memory": Measure("Resources", "Peak memory: library scan", "bytes", MEMORY, headline=True, short="Peak memory"),
    "use.memory.grid": Measure("Resources", "Peak memory: many movie lists", "bytes", MEMORY, short="Peak memory"),
    "use.memory.detail": Measure("Resources", "Peak memory: many movie pages", "bytes", MEMORY, short="Peak memory"),
    "use.memory.direct": Measure("Resources", "Peak memory: original file", "bytes", MEMORY, short="Peak memory"),
    "idle.cpu": Measure("Resources", "Processor at rest", "core", "Share of one core while nobody uses the server."),
    "use.cores.scan": Measure("Resources", "Cores used: library scan", "cores", CORES, None, short="Cores used"),
    "use.cores.grid": Measure("Resources", "Cores used: many movie lists", "cores", CORES, None, short="Cores used"),
    "use.cores.detail": Measure("Resources", "Cores used: many movie pages", "cores", CORES, None, short="Cores used"),
    "use.cores.direct": Measure("Resources", "Cores used: original file", "cores", CORES, None, short="Cores used"),
    "disk.data": Measure("Resources", "Data on disk", "bytes", "The server's database, posters and other files after the scan."),
    "disk.image": Measure("Resources", "Install size", "bytes", "The server's Docker image, unpacked."),
    "scan.read": Measure("Resources", "Read from disk by a scan", "bytes", "From the library and from the server's own data."),
    "scan.written": Measure("Resources", "Written to disk by a scan", "bytes", "Anything written more than once counts each time."),
}
PLAYS = {
    "start": ("First picture", "Until there's enough to show the first picture."),
    "buffer": ("10 seconds ready", "Until the first 10 seconds can be played."),
    "seek": ("Skip ahead", "From skipping far ahead until there's a picture again."),
    "resume": ("Resume", "From pressing Play on a movie that was left in the middle."),
}
PLAY_NAMES = {"direct": "Original file", "remux": "Sound converted", "transcode": "1080p to 720p", "hdr": "4K HDR to 1080p"}


def measure(name):
    """The measure of that name, or `None` for what is only noted."""
    if name in MEASURES:
        return MEASURES[name]
    if found := re.fullmatch(r"(start|buffer|seek|resume)\.(\w+)", name):
        what, says = PLAYS[found[1]]
        return Measure("Playback", f"{PLAY_NAMES[found[2]]}: {what[0].lower() + what[1:]}", "ms", says,
                       headline=name in ("start.direct", "buffer.transcode"), short=what)
    if found := re.fullmatch(r"(speed|cost|memory|cores)\.(\w+)\.(\d+)", name):
        section = "Transcoding" if KINDS[found[2]].method == "transcode" else "Streaming"
        many, kind = f"{found[3]} stream{'s' if found[3] != '1' else ''}", PLAY_NAMES[found[2]]
        inside = kind[0].lower() + kind[1:]
        return {
            "speed": Measure(section, f"{kind}: speed, {many}", "x", f"Times as fast as playback{', for the slowest stream' if found[3] != '1' else ''}.",
                             True, headline=name in ("speed.remux.1", "speed.transcode.1"), short=f"{kind}: speed"),
            "cost": Measure(section, f"{kind}: processor time, {many}", "cpu s", f"{WORK}, for each minute of video.", short=f"{kind}: processor time"),
            "memory": Measure("Resources", f"Peak memory: {inside}, {many}", "bytes", MEMORY, short=f"Peak memory, {many}"),
            "cores": Measure("Resources", f"Cores used: {inside}, {many}", "cores", CORES, None, short=f"Cores used, {many}"),
        }[found[1]]
    return None


def better(what):
    """Which way is better, in words: nothing where neither is."""
    return {True: "Higher is better.", False: "Lower is better.", None: ""}[what.more_is_better]


def play_of(name):
    """Which kind of playback a figure is of, or `None`: what was sent for it has to be what was asked for."""
    if name.startswith("quality."):
        return "transcode"
    words = name.split(".")
    return "direct" if "direct" in words else next((word for word in words[1:] if word in PLAY_NAMES), None)


def shown(value, unit, most=None):
    """A figure as people read it. `most` is the largest of those beside it: all of them are in the unit that it takes."""
    if value is None:
        return "–"
    if unit == "s":
        if value >= 60:
            minutes, rest = divmod(round(value), 60)
            hours, minutes = divmod(minutes, 60)
            return f"{hours} h {minutes} min" if hours else f"{minutes} min {rest} s"
        return f"{value:.2f} s" if value < 10 else f"{value:.1f} s"
    if unit == "ms":
        if max(value, most or 0) >= 1:
            return f"{value:.2f} s"
        value *= 1000
        return f"{value:.1f} ms" if value < 10 else f"{value:,.0f} ms"
    if unit == "cpu s":
        return f"{value:.2f} s" if value < 10 else f"{value:,.0f} s"
    if unit in ("bytes", "bytes/s"):
        per = "/s" if unit == "bytes/s" else ""
        return f"{value / 1e9:.2f} GB{per}" if value >= 1e9 else f"{value / 1e6:,.{1 if 0 < value < 1e7 else 0}f} MB{per}"
    if unit == "cores":
        return f"{value:.2f}"
    if unit == "x":
        return f"{value:.1f}×" if value < 100 else f"{value:,.0f}×"
    if unit == "per s":
        return f"{value:,.0f}/s"
    if unit == "core":
        return f"{value * 100:.1f}%"
    return f"{value:.1f}"
