"""The client that plays from every server: what it can play, and how it loads a stream.

It is the same for all of them: a browser-like player of H.264 video and AAC
stereo sound, in MP4 or HLS. It has no HEVC, HDR, MKV or AC-3, so the server
has to do the work that each kind of playback names."""

import re
import time
import urllib.parse
from dataclasses import dataclass


@dataclass(frozen=True)
class Kind:
    film: str
    says: str
    method: str
    height: int = 1080
    kbps: int = 0
    """The most it asks for, 0 for no limit."""


# The films have names that no server takes for a part of a release's, such as "Remux" or "4K".
KINDS = {
    "direct": Kind("Bench Alpha", "An MP4 with H.264 and AAC, sent as it is.", "direct"),
    "remux": Kind("Bench Bravo", "An MKV with H.264 and AC-3. The video stays as it is, and only the sound is converted.", "remux"),
    "transcode": Kind("Bench Alpha", "1080p H.264, converted to 720p at up to 4 Mbit/s.", "transcode", 720, 4000),
    "hdr": Kind("Bench Charlie", "4K HDR10 in HEVC, converted to 1080p without HDR at up to 10 Mbit/s.", "transcode", 1080, 10000),
}


@dataclass
class Segment:
    url: str
    seconds: float


@dataclass
class Playlist:
    segments: list
    init: str | None
    ended: bool
    variants: list


def parse_m3u8(text, base):
    playlist = Playlist([], None, "#EXT-X-ENDLIST" in text, [])
    seconds, variant = 0.0, False
    for line in map(str.strip, text.splitlines()):
        if line.startswith("#EXTINF:"):
            seconds = float(line[8:].split(",")[0])
        elif line.startswith("#EXT-X-MAP"):
            playlist.init = urllib.parse.urljoin(base, re.search(r'URI="([^"]+)"', line)[1])
        elif line.startswith("#EXT-X-STREAM-INF"):
            variant = True
        elif line and not line.startswith("#"):
            url = urllib.parse.urljoin(base, line)
            if variant:
                playlist.variants.append(url)
            else:
                playlist.segments.append(Segment(url, seconds))
            variant = False
    return playlist


class Playback:
    """One playback, from when Play is pressed."""

    FIRST_BYTES = 2 * 1024 * 1024
    """What a player reads of a file before it shows its first picture."""
    INDEX_BYTES = 512 * 1024
    NOT_YET = (202, 404, 425, 500, 503)
    """What servers answer for a segment or a playlist that isn't made yet."""

    def __init__(self, http, session=None):
        self.http = http.another()
        self.session = session
        self.pressed = time.perf_counter()
        self.direct = None
        self.url = None
        self.offset = 0.0
        """Where in the film the stream starts, for servers whose streams start at the asked place."""
        self.said = {}
        """What the server says it does."""
        self.init, self.segments, self.ended = None, [], False
        self.loaded = None
        """The `init` that was loaded."""

    @property
    def elapsed(self):
        return time.perf_counter() - self.pressed

    def fetch(self, url, wait=40.0):
        """Asks again until it is there, as players do."""
        until = time.perf_counter() + wait
        while True:
            answer = self.http.request("GET", url)
            if answer.status in (200, 206) and answer.body:
                return answer.body
            if answer.status not in (200, *self.NOT_YET):
                raise RuntimeError(f"GET {url[:160]} answered {answer.status}: {answer.body[:200]!r}")
            if time.perf_counter() > until:
                raise RuntimeError(f"{url[:160]} never came: {answer.status}")
            time.sleep(0.02)

    def read_range(self, start, size):
        answer = self.http.request("GET", self.direct, headers={"Range": f"bytes={start}-{start + size - 1}"})
        if answer.status != 206:
            raise RuntimeError(f"a range of the file answered {answer.status}")
        self.size = int(answer.headers["Content-Range"].split("/")[1])
        return answer.body

    def load_playlist(self):
        playlist = parse_m3u8(self.fetch(self.url).decode(), self.url)
        if playlist.variants:
            self.url = playlist.variants[0]
            playlist = parse_m3u8(self.fetch(self.url).decode(), self.url)
        self.segments, self.init, self.ended = playlist.segments, playlist.init, playlist.ended

    def wait_for_segment(self, number, wait=40.0):
        """Whether the stream has segment `number`, waited for where it is still being made."""
        until = time.perf_counter() + wait
        while len(self.segments) <= number:
            if self.ended:
                return False
            if time.perf_counter() > until:
                raise RuntimeError(f"segment {number} never came")
            if self.segments:
                time.sleep(0.02)
            self.load_playlist()
        return True

    def first_picture(self, share=0.0, start=0.0):
        """Loads what the first picture takes, and returns its bytes. For a film that was left in the middle: `share` is
        how far in that was, and `start` the same in seconds."""
        if self.direct:
            if not share:
                return self.read_range(0, self.FIRST_BYTES)
            # The start of the file says where everything in it is.
            self.read_range(0, self.INDEX_BYTES)
            return self.read_range(int(self.size * share), self.FIRST_BYTES)
        self.load_playlist()
        self.wait_for_segment(0)
        return self.fetch_at(start)

    def fetch_at(self, seconds):
        """Loads what the picture at that second takes."""
        number = self.segment_at(seconds)
        if number is None:
            raise RuntimeError(f"the stream from {self.offset:.0f} s doesn't say where second {seconds:.0f} is")
        if self.init and self.init != self.loaded:
            # Once for each stream: it says how all of its segments are to be read.
            data, self.loaded = self.fetch(self.init), self.init
            return data + self.fetch(self.segments[number].url)
        return self.fetch(self.segments[number].url)

    def buffer(self, seconds):
        """Loads on after the first picture, until `seconds` of the film are there."""
        held, number = self.segments[0].seconds, 1
        while held < seconds and self.wait_for_segment(number):
            self.fetch(self.segments[number].url)
            held += self.segments[number].seconds
            number += 1

    def segment_at(self, seconds):
        """Which segment holds that second of the film, or `None` where the playlist doesn't say yet."""
        at = self.offset
        for number, segment in enumerate(self.segments):
            at += segment.seconds
            if at > seconds:
                return number
        return None

    def stream(self, until):
        """Loads the stream as fast as it is made: each segment's seconds and bytes, until the clock says `until`."""
        if self.init:
            yield 0.0, self.fetch(self.init)
        number = 0
        while time.perf_counter() < until and self.wait_for_segment(number):
            yield self.segments[number].seconds, self.fetch(self.segments[number].url)
            number += 1
