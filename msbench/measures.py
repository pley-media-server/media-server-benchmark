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
    more_is_better: bool = False
    headline: bool = False
    """Whether it is among the few at the top of the report."""


SECTIONS = {
    "Starting": "From starting the container to the first answer of a server that is ready.",
    "Library": "A first scan of a library the server has never seen, then the same library again.",
    "Browsing": "The requests that fill a page, with the library above in it.",
    "Playback": "From pressing Play, for a client that plays H.264 and AAC and nothing else.",
    "Streaming": "Streams that need no new picture: the film as it is, and with only its sound converted.",
    "Transcoding": "Streams that need a new picture, made in software.",
    "Resources": "What each server uses of the computer: its processor, memory and disk, at rest and at each kind of work.",
}

MEMORY = "Of the server's own. Files that the system keeps in memory for it aren't counted."
CORES = "On average. A server that does the work in less time can use more: the processor time says what it costs."

MEASURES = {
    "startup.fresh": Measure("Starting", "First start", "s", "A new server, with nothing set up."),
    "startup.again": Measure("Starting", "Start after that", "s", "The same server, set up, started again."),
    "startup.library": Measure("Starting", "Start with its library", "s", "Once more, after the library was scanned."),
    "startup.plays": Measure("Starting", "Until it plays", "s", "From that start to the first picture of a film."),
    "scan.first": Measure("Library", "First title listed", "s", "From adding the libraries."),
    "scan.listed": Measure("Library", "All titles listed", "s", "When the server first counts every video."),
    "scan.done": Measure("Library", "Scan finished", "s", "When the server says so, has every video and has read the files.",
                         headline=True),
    "scan.quiet": Measure("Library", "Background work finished", "s", "When it also stops working after the scan.", headline=True),
    "scan.cpu": Measure("Library", "Processor time of the scan", "cpu s", "Until the background work is finished."),
    "rescan.done": Measure("Library", "Scan with nothing changed", "s", "Until the server last worked for it."),
    "rescan.cpu": Measure("Library", "Processor time of that", "cpu s", "A scan that many run every few hours."),
    "add.read": Measure("Library", "New movies", "s", "From asking for a scan until it has read a few added movies."),
    "browse.home": Measure("Browsing", "Home", "ms", "All of its rows."),
    "browse.grid": Measure("Browsing", "100 movies by title", "ms", "The first of the library.", headline=True),
    "browse.grid_deep": Measure("Browsing", "100 movies by title, far down", "ms", "From 80% of the library."),
    "browse.detail": Measure("Browsing", "A movie's page", "ms", "Its details and files, each movie for the first time."),
    "browse.episodes": Measure("Browsing", "A season's episodes", "ms", "Each season for the first time."),
    "browse.search": Measure("Browsing", "Search", "ms", "Movies and shows with a word, another one each time."),
    "posters.first": Measure("Browsing", "Posters, first time", "ms", "A screen of them over 6 connections."),
    "posters.again": Measure("Browsing", "Posters after that", "ms", "The same ones again."),
    "busy.grid": Measure("Browsing", "100 movies by title, while it transcodes", "ms", "With two films transcoded at once."),
    "busy.detail": Measure("Browsing", "A movie's page, while it transcodes", "ms", "With two films transcoded at once."),
    "load.grid": Measure("Browsing", "Many at once: movies", "per s", "Requests answered over many connections.", True),
    "load.detail": Measure("Browsing", "Many at once: movies' pages", "per s", "Requests answered over many connections.", True),
    "load.cpu.grid": Measure("Browsing", "Processor time of 1,000 of those: movies", "cpu s", "For 100 movies each."),
    "load.cpu.detail": Measure("Browsing", "Processor time of 1,000 of those: movies' pages", "cpu s", "For one movie each."),
    "direct.rate": Measure("Streaming", "The film as it is", "bytes/s", "All viewers together, as fast as they can read.", True),
    "direct.cpu": Measure("Streaming", "Processor time of that", "cpu s", "For each GB sent, with what some servers go on to do afterwards."),
    "quality.transcode": Measure("Transcoding", "Picture quality at 720p", "VMAF", "How close it is to the film: 100 is the same.", True),
    "quality.low": Measure("Transcoding", "Its worst moments", "VMAF", "What 19 of 20 frames are better than.", True),
    "idle.memory": Measure("Resources", "Memory at rest", "bytes", MEMORY, headline=True),
    "scan.memory": Measure("Resources", "Most memory: the scan", "bytes", MEMORY, headline=True),
    "use.memory.grid": Measure("Resources", "Most memory: many ask for movies", "bytes", MEMORY),
    "use.memory.detail": Measure("Resources", "Most memory: many open a movie's page", "bytes", MEMORY),
    "use.memory.direct": Measure("Resources", "Most memory: sending a film as it is", "bytes", MEMORY),
    "idle.cpu": Measure("Resources", "Processor at rest", "core", "The share of one core."),
    "use.cores.scan": Measure("Resources", "Cores in use: the scan", "cores", CORES),
    "use.cores.grid": Measure("Resources", "Cores in use: many ask for movies", "cores", CORES),
    "use.cores.detail": Measure("Resources", "Cores in use: many open a movie's page", "cores", CORES),
    "use.cores.direct": Measure("Resources", "Cores in use: sending a film as it is", "cores", CORES),
    "disk.data": Measure("Resources", "Data on disk", "bytes", "The server's own, once the library is scanned."),
    "disk.image": Measure("Resources", "The server itself on disk", "bytes", "Its Docker image, unpacked."),
    "scan.read": Measure("Resources", "Read from disk by the scan", "bytes", "Of the library and its own data."),
    "scan.written": Measure("Resources", "Written to disk by the scan", "bytes", "With what is written more than once."),
}
PLAYS = {
    "start": ("first picture", "Until what the first picture takes is loaded."),
    "buffer": ("10 seconds loaded", "Until 10 seconds of the film are loaded."),
    "seek": ("after a jump", "From a jump far ahead to the picture there."),
    "resume": ("resumed in the middle", "From pressing Play on a film that was left in the middle."),
}
PLAY_NAMES = {"direct": "Played as it is", "remux": "Sound converted", "transcode": "1080p to 720p", "hdr": "4K HDR to 1080p"}


def measure(name):
    """The measure of that name, or `None` for what is only noted."""
    if name in MEASURES:
        return MEASURES[name]
    if found := re.fullmatch(r"(start|buffer|seek|resume)\.(\w+)", name):
        what, says = PLAYS[found[1]]
        return Measure("Playback", f"{PLAY_NAMES[found[2]]}: {what}", "ms", f"{says} {KINDS[found[2]].says}.",
                       headline=name in ("start.direct", "buffer.transcode"))
    if found := re.fullmatch(r"(speed|cost|memory|cores)\.(\w+)\.(\d+)", name):
        section = "Transcoding" if KINDS[found[2]].method == "transcode" else "Streaming"
        many = f"{found[3]} stream{'s' if found[3] != '1' else ''}"
        title = f"{PLAY_NAMES[found[2]]}, {many}"
        return {
            "speed": Measure(section, f"{title}: speed", "x", "Times faster than it is watched, for the viewer who gets the least.",
                             True, headline=name == "speed.transcode.1"),
            "cost": Measure(section, f"{title}: processor time", "cpu s", "For each minute of film."),
            "memory": Measure("Resources", f"Most memory: {title[0].lower() + title[1:]}", "bytes", MEMORY),
            "cores": Measure("Resources", f"Cores in use: {title[0].lower() + title[1:]}", "cores", CORES),
        }[found[1]]
    return None


def play_of(name):
    """Which kind of playback a figure is of, or `None`: what was sent for it has to be what was asked for."""
    if name.startswith("quality."):
        return "transcode"
    words = name.split(".")
    return "direct" if "direct" in words else next((word for word in words[1:] if word in PLAY_NAMES), None)


def shown(value, unit):
    """A figure as people read it."""
    if value is None:
        return "–"
    if unit == "s":
        if value >= 60:
            minutes, rest = divmod(round(value), 60)
            hours, minutes = divmod(minutes, 60)
            return f"{hours} h {minutes} min" if hours else f"{minutes} min {rest} s"
        return f"{value:.2f} s" if value < 10 else f"{value:.1f} s"
    if unit == "ms":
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
