"""How everything is measured and what to watch for, in words. The reports show it, and docs/METHODOLOGY.md has the
same: `python3 -m msbench.method` writes it there, and a test sees that it did."""

import os
import re


METHOD = 1
"""Changes when a figure starts to mean something else: results of different methods can't be compared."""

RULES = (
    "Every server runs from the image its makers publish, with its own defaults, alone on the same cores and with the "
    "same memory. What had to be changed for one of them is listed in each report. Every setting is in its file in "
    "msbench/servers.",
    "Every round starts each from nothing. Every second round goes through them backwards, and each such pair begins with "
    "another server.",
    "The library and the films are the same files for all, and can only be read.",
    "None reaches the internet but Plex, which downloads the codecs it can't work without.",
    "The player is the same for all: H.264 up to 1080p and AAC in stereo, in MP4 or HLS. Those that ask are told that it "
    "plays MP3 too. No film here has that.",
    "What some servers do beside a scan and others don't is off where it can be: online metadata, previews for the seek bar, "
    "chapter pictures, pictures taken out of videos, loudness, the detection of intros and credits, and watching folders.",
    "To slow a stream down once it is well ahead of its viewer is off for all. Some do that by default, which saves work at "
    "home, and would hide here how fast they can be.",
    "What measures has cores of its own where Docker has at least two more than a server gets, and talks to a server over "
    "Docker's network with nothing between.",
    "Each server first gets one video of each kind and the films, and plays each of those for a moment, so that what it does "
    "only once in its life is over. Before each test of browsing and playback it is waited for until it rests, and after a start "
    "for at least half a minute.",
    "Nothing of the library is in the system's memory before its scan, and all of the films are before they are played.",
    "Every container has 1 GB of shared memory, where Docker alone would give 64 MB, and no swap.",
    "Before and after each test, the speed of the servers' cores is measured for about a third of a second, and how long their "
    "disk takes for a small write. While the cores are more than 15% slower than usual, or the disk several times, as when "
    "another program runs, the next test waits for up to a minute. On macOS and Linux, what "
    "other programs use is looked at during the tests too. What was measured while the computer was slow or busy is named in "
    "the report.",
    "Every image is pulled before a run, so each server is in its newest version, or in the one that the settings name.",
    "Any servers and any tests can be run alone. What a test needs is done for it first, such as the scan before pages are "
    "opened. Only compare runs of the same tests: without the library, a server has less in its database while it plays films, "
    "and less in its memory.",
    "Figures are medians of all tries in all rounds. Trust a difference that is in every round and larger than what a server's own "
    "figures differ by, which the reports show beside each.",
)

TESTS = {
    "Starting": {
        "how": [
            "From the moment that Docker says the container started to the first answer of a server that is ready. It is "
            "asked every 5 ms, and one that says it is still loading isn't ready. After the start with its library, the same "
            "client then signs in, looks for a film, and asks for it until it plays.",
        ],
        "caveats": [
            "Each start is measured once a round, so one slow read from the disk shows.",
            "The first start makes a server's database and its keys. Nobody waits for that twice.",
            "Some servers answer before they are fully ready, and others only after. “Until it plays” is the same for all.",
            "The start with its library is the one that people have after a restart. An update can also change the database, and a "
            "much larger library can take longer.",
        ],
    },
    "Library": {
        "how": [
            "From when the scan starts: as the first library is added, or for a server that has to be asked to scan, when it "
            "is. Titles are counted until the server has every video. The scan is finished when the server says so and knows "
            "the codec of the first 100 movies and the first 100 episodes, or of an episode its length where a server's list has no "
            "codec. Its background work is finished once it uses less than 12% of a core for 4 seconds. It is followed for 5 "
            "minutes, and what takes longer is named.",
            "A scan with nothing changed can be over before anyone could ask. Its end is when the server last used a third of "
            "a core for 20 ms, or when it says that it is done where that is later.",
        ],
        "caveats": [
            "The made videos are 20 seconds long and on a fast disk. A scan reads a little of each file however long it is, "
            "but a slow disk or a network share takes most of the time of any scan, and makes the servers more alike.",
            "Most of them are H.264 and HEVC in MKV and MP4, as in most libraries, and a few are AV1, TS and AVI. A server can "
            "read one kind much faster than another, so a library of old or rare files gives other figures.",
            "Online metadata is off. In most homes it takes longer than the scan.",
            "Servers do different things in a scan, and not all of it can be turned off: Plex takes pictures out of every "
            "video, Silo makes its posters in every size, and Jellyfin makes blurred stand-ins for them. Look at “What's "
            "special about these servers” and at the posters' figures too.",
            "How many files a server reads at once can depend on its cores. With more of them, results can differ.",
            "Most servers list a title before they have read its file, so all titles listed isn't yet a finished scan.",
            "A server is asked for its count less often the longer the scan takes, so a long scan's times are right to about 3%. "
            "Asking takes up to about 3% of a core of the scan's processor time.",
            "On macOS and Windows, Docker runs in a virtual machine, and the computer itself can have its disk in memory.",
            "New movies are found by a scan that is asked for. How soon a server sees them by itself isn't measured.",
        ],
    },
    "Browsing": {
        "how": [
            "The same questions to each server's own API: its libraries and everything on the home page, 100 movies by title, "
            "a movie, a season's episodes, and the movies and shows with a word. They are asked as its web app asks them "
            "where that is known: compressed, and where a page takes several requests, the first alone and the others over 6 "
            "connections.",
            "Each movie, season and word is asked for once, as a server that remembers its last answer would otherwise be measured "
            "by that. The home page and the first 100 movies are asked for again and again, as people open them. Then pages are "
            "opened while two films are transcoded, with movies that weren't opened yet, and by many connections at once.",
        ],
        "caveats": [
            "This is the server's part of the wait. Its app then has to draw the page, which often takes longer.",
            "All of these servers answer most pages faster than anyone can notice. Differences count with larger libraries, "
            "slower computers and more people.",
            "Apps load their lists in different ways: most ask for about 100 titles at a time, and Pley's asks for 300 and then "
            "for all the others at once. 100 is asked of each here.",
            "Servers put more or less into an answer, and have more or fewer rows on their home page. Silo's fills three of its "
            "rows at first, and the others as one scrolls.",
            "A movie's page is its details and files. Similar titles and extras, which some apps ask for beside them, aren't in it.",
            "The account has watched nothing. A home with years of history asks more of a server.",
            "Posters are small pictures that the server makes from larger ones, in the format and quality that it picks for "
            "Chrome, so some are twice as many bytes as others. They are 300 pixels wide, and Pley's 320, the next size that "
            "it makes. One that made them during its scan only has to send them.",
            "Many at once is far more than a household asks for. It shows what is left for a small computer.",
        ],
    },
    "Playback": {
        "how": [
            "From the request that starts a playback until the client has what its first picture takes: the first 2 MB of a file, "
            "or the playlists and the first segment of a stream. Then until 10 seconds of film are there, after a jump to "
            "a place far ahead, and when a film is resumed in its middle.",
        ],
        "caveats": [
            "The player's own work isn't in it: decoding and drawing can take longer than these waits.",
            "Servers make segments of different lengths, and a short first one is there sooner. 10 seconds loaded is nearly the "
            "same for all: whole segments are loaded, so it can be a few seconds more where those are long.",
            "The client plays only what a browser does. Many apps on TVs play HEVC, HDR, MKV and AC-3 as they are, and need none of "
            "these conversions.",
            "Whether a jump lands at the right second isn't looked at. That what comes is the piece that the server lists for it is.",
            "Every server is asked for HLS, so that one client can play from all. The apps of some would use DASH or a single "
            "file where they can.",
            "The network has no delay. Far from home, each request that a server needs before the first picture costs a round "
            "trip more.",
            "The films are in the system's memory already, so a disk that has to wake up isn't part of it.",
            "The very first playback of each kind isn't counted. It is in results.jsonl.",
            "Some servers only convert 4K HDR's colors with a paid plan, which the tests don't have.",
        ],
    },
    "Streaming": {
        "how": [
            "Eight viewers read the film in pieces of 8 MB as fast as they can. Then the video is sent as it is and only the sound "
            "converted, loaded as fast as it is made. Speed and processor time are counted from the first segment to the last one "
            "that came in some seconds, and speed is that of the viewer who gets the least.",
        ],
        "caveats": [
            "Every server sends a file faster than any home network carries it. Its processor time is what counts.",
            "With only the sound converted, a stream is far faster than anyone needs. Its processor time says more.",
            "At home, some servers slow a stream down once it is some minutes ahead of its viewer. That is off here.",
        ],
    },
    "Transcoding": {
        "how": [
            "Streams are loaded as fast as they are made. Speed is how much film the viewer who gets the least has for each second, "
            "from the first segment to the last one that came in some seconds: 1× just keeps up, and below that the film stops. The "
            "same stream's first minute is then compared with the film by VMAF, which says how close the picture is to it.",
        ],
        "caveats": [
            "All of it is done by the processor. With a graphics chip results can differ, and some servers only use one "
            "with a paid plan.",
            "Each server picks its own encoder settings, and some change them while a film plays. A faster one may give a worse "
            "picture, or use more of the bitrate: look at speed, quality and bitrate together.",
            "The quality is of one film at 720p. Of 4K HDR it isn't measured. Made films are simpler than real ones, and the "
            "figures of the two can't be compared.",
            "A hatched figure is of a stream that wasn't what was asked for, and so of other work.",
            "No subtitles are drawn into the picture, which many real transcodes are for.",
        ],
    },
    "Resources": {
        "how": [
            "The kernel's own counters of the container, with every process that the server starts: processor time, memory looked "
            "at four times a second, and bytes read from and written to the disk. They are taken of scans, of many requests at "
            "once, of streams and at rest. At rest is after the library's tests, once its memory hasn't fallen for a while.",
        ],
        "caveats": [
            "Memory is what the server itself asked for. Files that the system keeps in memory for it aren't counted, as it gives "
            "them back; `docker stats` shows some of them. Streams that a server keeps in shared memory are counted.",
            "So is a database or a program that a server maps into its memory from a file: that isn't counted either.",
            "The data on disk depends on the posters. Plex and Silo keep copies of them, and real ones are of all sizes.",
            "A peak shorter than a quarter of a second can be missed.",
            "Some servers give memory back only many minutes after a scan, which is later than this looks.",
            "More cores in use isn't worse by itself: work that is done sooner uses more at once. The processor time of a scan or "
            "a minute of film says what it costs.",
            "What runs at night, such as backups and cleaning up, isn't seen, nor is what is written over a day at rest.",
            "A server with its own database in its container, such as Silo, has that in every figure.",
        ],
    },
}

NOT_COVERED = (
    "Graphics chips (hardware transcoding), and streams in HEVC or AV1. For many it is what matters most.",
    "Subtitles drawn into the picture, and sound in surround.",
    "Online metadata, music, photos and Live TV.",
    "How a server does over months, with many people's history, from a slow disk or over a slow network.",
    "Electricity, and a scan while people watch.",
    "The servers' apps, and what they can do. The fastest server isn't the best one for you if it lacks what you need.",
)

VERSIONS = {1: "January 2027: the first."}
START, END = "<!-- written by msbench/method.py -->", "<!-- until here -->"


def markdown():
    out = ["## The same for every server", "\n".join(f"- {rule}" for rule in RULES), "## The tests, and what to watch for"]
    for section, said in TESTS.items():
        out += [f"### {section}", *said["how"], "Watch for:", "\n".join(f"- {line}" for line in said["caveats"])]
    out += ["## What isn't measured", "\n".join(f"- {line}" for line in NOT_COVERED),
            "## Versions of the method", "\n".join(f"- **{number}**, {says}" for number, says in VERSIONS.items())]
    return "\n\n".join(out)


def written(document):
    """The document with the part between the two marks as it is here."""
    return re.sub(f"{re.escape(START)}.*{re.escape(END)}", lambda _: f"{START}\n\n{markdown()}\n\n{END}", document, flags=re.S)


if __name__ == "__main__":
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "METHODOLOGY.md")
    with open(path) as file:
        document = written(file.read())
    with open(path, "w") as file:
        file.write(document)
