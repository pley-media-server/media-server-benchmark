"""How everything is measured and what to watch for, in words. The reports show it, and docs/METHODOLOGY.md has the
same: `python3 -m msbench.method` writes it there, and a test sees that it did."""

import os
import re


METHOD = 1
"""Changes when a figure starts to mean something else: results of different methods can't be compared."""

RULES = (
    ("Official images, default settings", "Every server runs from the Docker image that its makers publish, with its default settings. Each "
     "report lists what had to be changed, and msbench/servers has every setting."),
    ("One at a time, on the same hardware", "Each server runs alone, on the same processor cores and with the same amount of memory."),
    ("A clean install every round", "Every round starts each server from nothing. The order changes between rounds, so no server always goes first."),
    ("The same files", "All servers get the same library and the same test movies, and can't change them."),
    ("No internet", "Servers can't reach the internet. Plex is the exception, as it has to download the codecs it needs."),
    ("The same player", "One client plays from every server. It supports what a web browser does: H.264 up to 1080p with AAC in stereo, as MP4 "
     "or HLS. Servers that ask are told that it plays MP3 too, which no movie here has."),
    ("Extra work turned off", "Some servers do extra work during a scan that others don't. It's off wherever a setting allows it: online metadata, "
     "seek bar previews, chapter images, images taken from videos, loudness analysis, intro and credits detection, and watching folders for changes."),
    ("No slowing down", "Some servers slow a stream down once it's well ahead of the viewer. That saves power at home, but would hide how fast they "
     "can be, so it's off for all of them."),
    ("A separate load generator", "The program that sends the requests has processor cores of its own, if Docker has at least two to spare. It talks to "
     "each server directly over Docker's network."),
    ("A warm-up before the timing", "Each server first gets one video of each type and the test movies, and plays each of those for a moment, so work that "
     "only happens once isn't timed. Before each browsing and playback test, the benchmark waits until the server is idle, and for at least 30 seconds "
     "after a start."),
    ("Nothing cached for a scan", "The library is cleared from the system's memory before a scan, so it has to come from the disk. The movies are "
     "loaded into memory before they're played, so the disk makes no difference there."),
    ("The same container limits", "Every container has 1 GB of shared memory instead of Docker's usual 64 MB, and no swap."),
    ("Disturbances are noticed", "The speed of the processor and the disk is checked before and after each test. If the processor is more than 15% slower "
     "than usual, or the disk several times slower, the next test waits for up to a minute. On macOS and Linux, other programs' processor use is "
     "watched during the tests too. The report names everything that was measured during a disturbance."),
    ("The newest versions", "Images are downloaded again before each run, so each server is in its newest version, unless the settings name another."),
    ("Only compare the same tests", "Servers and tests can be run on their own, and anything a test needs is done first. Only compare runs of the same "
     "tests: without the library tests, for example, a server has less in its database and in memory while it plays movies."),
    ("Medians", "Every figure is the median of all tries in all rounds. Trust a difference if it's there in every round, and larger than the range of a "
     "server's own results, which is listed with each figure."),
)
"""Each with a few words that say what it is about."""

TESTS = {
    "Startup": {
        "how": [
            "The clock starts when Docker says that the container has started. It stops at the first answer from a server that's ready. The server is asked "
            "every 5 ms, and an answer that it's still loading doesn't count. For “Restart until a movie plays”, the client then signs in, finds a "
            "movie and asks for it until it plays.",
        ],
        "caveats": [
            "Each start is timed once per round, so a single slow read from the disk can show.",
            "On its first start, a server creates its database and keys. That only happens once.",
            "Some servers answer before they're fully ready, and others only after. “Restart until a movie plays” treats them all the same.",
            "An update that changes the database, or a much larger library, can make a restart take longer than here.",
        ],
    },
    "Library": {
        "how": [
            "The clock starts with the scan: when the first library is added, or for a server that has to be told to scan, when it's told. The scan is finished "
            "when the server lists every video, says that it's done, and knows the codec of the first 100 movies and the first 100 episodes. If a "
            "server's list has no codec for episodes, it has to know their length.",
            "Background work is finished once the server uses less than 12% of a core for 4 seconds. It's watched for 5 minutes, and the report names any "
            "server that needs longer.",
            "A rescan can be over before anyone could ask about it. It ends when the server last used a third of a core for 20 ms, or when the server says "
            "that it's done, whichever is later.",
        ],
        "caveats": [
            "The test videos are 20 seconds long and on a fast disk. A scan reads only a little of each file, so their length hardly matters. On a slow "
            "disk or a network share, reading takes most of the time, and the servers end up closer together.",
            "Most files are H.264 or HEVC in MKV and MP4, as in most libraries, with a few in AV1, TS and AVI. A server can be much faster with one type "
            "than with another, so an unusual library gives other results.",
            "Online metadata is off. In most homes, downloading it takes longer than the scan.",
            "Servers don't all do the same work in a scan, and some of it can't be turned off. Plex takes pictures out of every video, Silo makes its "
            "posters in every size, and Jellyfin makes blurred previews of them. The notes on each server say more, and the poster results show the "
            "other side of it.",
            "How many files a server reads at once can depend on its number of cores, so results can differ with more of them.",
            "Most servers list a title before they've read its file. That all titles are listed doesn't mean that the scan is finished.",
            "The longer a scan takes, the less often a server is asked how far it is, so long scans are accurate to about 3%. Asking uses up to "
            "about 3% of a core, which is included in the scan's processor time.",
            "On macOS and Windows, Docker runs in a virtual machine, and the computer itself can keep that machine's disk in memory.",
            "New movies are found by a scan that's asked for. How soon a server notices them by itself isn't measured.",
        ],
    },
    "Browsing": {
        "how": [
            "Each server's own API is asked for the same things: everything on the home page, 100 movies by title, one movie, the episodes of one season, "
            "and a search. Where it's known how the server's web app asks, the requests are the same: compressed, and for a page that takes several, the "
            "first on its own and the others over 6 connections.",
            "Each movie, season and word is requested only once, so a remembered answer doesn't count. The home page and the first 100 movies are "
            "requested again and again, as people open them. Then pages are opened while two movies are transcoded, and after that over many connections "
            "at once.",
        ],
        "caveats": [
            "This is only the server's part of the wait. The app then has to draw the page, which often takes longer.",
            "These servers answer most pages faster than anyone can notice. The differences matter with larger libraries, slower computers and more people.",
            "Apps load their lists in different ways. Most ask for about 100 titles at a time. Pley's app asks for 300, and then for all the others at once. "
            "Here, every server is asked for 100.",
            "Some servers send more with an answer than others, or have more rows on their home page. Silo's home page loads three rows first, and the others "
            "as you scroll.",
            "A movie page is its details and files here. Similar titles and extras, which some apps also load, aren't included.",
            "The account hasn't watched anything yet. A home page with years of history is more work.",
            "Servers resize posters in the format and quality that they pick for Chrome, so some are twice as large as others. They're 300 pixels wide, and "
            "320 from Pley, which is the next size it makes. A server that resized them during the scan only has to send them.",
            "“Many at once” is far more than a household needs. It shows how much room is left on a small computer.",
        ],
    },
    "Playback": {
        "how": [
            "The clock starts with the request to play. It stops when the client has enough for the first picture: the first 2 MB of a file, or the "
            "playlists and the first segment of a stream. It's also timed until 10 seconds are ready, after skipping far ahead, and when a movie is resumed "
            "in the middle.",
        ],
        "caveats": [
            "The player's own work isn't included. Decoding and drawing can take longer than these waits.",
            "Servers cut streams into segments of different lengths, and a short first one arrives sooner. “10 seconds ready” evens that out. Only whole "
            "segments are loaded, so with long ones it can be a few seconds more.",
            "The client plays only what a web browser does. Many TV apps play HEVC, HDR, MKV and AC-3 as they are, and need none of these conversions.",
            "After skipping, it's checked that the server sends the segment it lists for that place, but not that the place is right to the second.",
            "Every server is asked for HLS, so that one client can play from all of them. Some servers' own apps would use DASH or a single file.",
            "The network has no delay here. Away from home, each request that a server needs before the first picture takes a round trip longer.",
            "The test movies are in memory already, so a disk that has to wake up isn't part of this.",
            "The very first playback of each kind isn't counted. It's in results.jsonl.",
            "Some servers only convert HDR colors with a paid plan, which the tests don't have.",
        ],
    },
    "Streaming": {
        "how": [
            "Eight viewers download the original file in pieces of 8 MB, as fast as they can. Then the video is sent as it is with only its sound converted, "
            "and is loaded as fast as the server makes it. Speed and processor time count from the first segment to the last one that arrives within a "
            "few seconds. With several streams, the speed is that of the slowest.",
        ],
        "caveats": [
            "Every server sends files faster than a home network can carry them, so the processor time matters more than the speed.",
            "With only the sound converted, every stream is far faster than anyone needs. Here too, the processor time says more.",
            "At home, some servers slow a stream down once it's a few minutes ahead of the viewer. That's off here.",
        ],
    },
    "Transcoding": {
        "how": [
            "Streams are loaded as fast as the server makes them. Speed is how many seconds of video are ready for each second that passes: 1× just "
            "keeps up with playback, and below that the movie stops. It counts from the first segment to the last one that arrives within a few seconds. With "
            "several streams, it's that of the slowest.",
            "Picture quality compares the first minute of a single stream with the original. It uses VMAF, which is made to match what viewers see.",
        ],
        "caveats": [
            "The processor does all of the work. With a graphics chip the results can be different, and some servers only use one with a paid plan.",
            "Each server picks its own encoder settings, and some change them while a movie plays. Faster settings can give a worse picture or a higher "
            "bitrate, so look at speed, quality and bitrate together.",
            "Quality is only measured with one stream. A server that picks faster settings when it's busy can have a worse picture with several.",
            "Quality is measured with one movie at 720p, and not for 4K HDR. Generated movies are simpler than real ones, so results with the two can't be "
            "compared.",
            "A striped bar means that the server didn't send what was asked for, so its work can't be compared.",
            "No subtitles are drawn into the picture, which is what many real transcodes are for.",
        ],
    },
    "Resources": {
        "how": [
            "These are the system's own counters for the container, with every process that the server starts: processor time, memory, checked four times a "
            "second, and what's read from and written to the disk. They cover scans, many requests at once, streams, and the server at rest. “At rest” is "
            "after the library tests, once the memory has stopped going down.",
        ],
        "caveats": [
            "Memory is what the server itself asked for. The files that the system keeps in memory for it aren't counted, as it gives them back when "
            "something else needs the room; `docker stats` includes some of them. Streams that a server keeps in shared memory are counted.",
            "A database or a program that a server maps into memory from a file isn't counted either.",
            "How much data is on disk depends on the posters. Plex and Silo keep copies of them, and real ones come in all sizes.",
            "A peak shorter than a quarter of a second can be missed.",
            "Some servers give memory back only many minutes after a scan, which is later than this test looks.",
            "Using more cores isn't worse by itself, as work that's done sooner uses more at once. Processor time says what a scan or a minute of video "
            "really takes.",
            "Nightly jobs, such as backups and cleanup, aren't included, and neither is what's written over a day at rest.",
            "If a server's container has its own database in it, as Silo's does, that's part of every figure.",
        ],
    },
}

NOT_COVERED = (
    "Hardware transcoding, and streams in HEVC or AV1. For many people, that's what matters most.",
    "Subtitles drawn into the picture, and surround sound.",
    "Online metadata, music, photos and Live TV.",
    "How a server does after months of use, with many people's history, or with a slow disk or network.",
    "Power use, and scans while people watch.",
    "The apps, and what they can do. The fastest server isn't the best one for you if it lacks what you need.",
)

VERSIONS = {1: "January 2027: the first."}
START, END = "<!-- written by msbench/method.py -->", "<!-- until here -->"


def markdown():
    out = ["## The same for every server", "\n".join(f"- **{title}.** {says}" for title, says in RULES), "## The tests, and what to keep in mind"]
    for section, said in TESTS.items():
        out += [f"### {section}", *said["how"], "Keep in mind:", "\n".join(f"- {line}" for line in said["caveats"])]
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
