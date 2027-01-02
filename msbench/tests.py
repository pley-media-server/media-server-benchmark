"""The tests that there are, what each needs, and which of them a run was asked for."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Test:
    says: str
    figures: str
    """A pattern of the measures that it is there for."""
    library: bool = False
    """Whether it needs the library scanned. Then the scan's own figures are in the report too."""
    films: bool = False


def playing(what, kinds, steps, needs=""):
    return {kind: Test(f"{what} {says}{needs}", rf"({steps})\.{kind}(\..*)?", films=True) for kind, says in kinds.items()}


TESTS = {
    "startup": {
        "new": Test("the first start of a new server, and the next", r"startup\.(fresh|again)"),
        "library": Test("a start with the library there, until a movie plays", r"startup\.(library|plays)", True, True),
    },
    "library": {
        "scan": Test("the first scan", r"(scan|disk)\..*", True),
        "rescan": Test("a scan with nothing changed", r"rescan\..*", True),
        "new": Test("a scan that finds new movies", r"add\..*", True),
    },
    "browsing": {
        "pages": Test("home, movies, a movie, a season and search", r"browse\..*", True),
        "posters": Test("a page's posters", r"posters\..*", True),
        "busy": Test("pages while movies are transcoded", r"busy\..*", True, True),
        "many": Test("pages for many at once", r"load\..*", True),
    },
    "playback": playing("the wait for", {
        "direct": "a file as it is", "remux": "a movie with its sound converted", "transcode": "1080p to 720p",
        "hdr": "4K HDR to 1080p"}, "start|buffer|seek|resume"),
    "streaming": {
        "direct": Test("a file as it is, to several viewers", r"direct\..*", films=True),
        "remux": Test("movies with their sound converted, at once", r"(speed|cost|cores|memory)\.remux\..*", films=True),
    },
    "transcoding": playing("speed, cost and picture of", {"transcode": "1080p to 720p", "hdr": "4K HDR to 1080p"},
                           "speed|cost|cores|memory|quality"),
    "idle": {"": Test("what it uses with nobody watching", r"idle\..*", True)},
}
ALL = {f"{group}.{part}" if part else group: test for group, parts in TESTS.items() for part, test in parts.items()}


def known(name):
    return name in TESTS or name in ALL


def chosen(names):
    """Each test that `names` has, by itself ("playback.hdr") or with its group ("playback"), in the order of `ALL`."""
    return [name for name in ALL if name in names or name.split(".")[0] in names]


def needs_library(names):
    return any(ALL[name].library for name in chosen(names))


def needs_films(names):
    return any(ALL[name].films for name in chosen(names))


def plays(names):
    """The kinds of playback that any of the tests has."""
    found = [name.partition(".") for name in chosen(names)]
    return [kind for kind in TESTS["playback"]
            if any(group in ("playback", "streaming", "transcoding") and part == kind for group, _, part in found)]


def described(names):
    """ "all", or the groups that are whole and the single tests of the others."""
    found = chosen(names)
    if len(found) == len(ALL):
        return "all"
    said = []
    for group in TESTS:
        its = [name for name in found if name.split(".")[0] == group]
        said += [group] if len(its) == len(TESTS[group]) else its
    return ", ".join(said)
