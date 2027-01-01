"""The settings of a run: benchmark.example.toml says what each of them does."""

import copy
import json
import os
import re
import shlex
import tomllib

from .media import KINDS as LIBRARY_KINDS
from .media import MOST_TITLES, plan
from .servers import BROKEN, BUILT_IN, NAME, SERVERS
from .tests import TESTS, known, needs_library

DEFAULTS = {
    "servers": sorted(BUILT_IN),
    "tests": list(TESTS),
    "rounds": 3,
    "limits": {"cpus": 4, "memory": "4g", "scan": "1h", "background": "5m", "start": "3m"},
    "library": {
        "videos": 2000, "movies": 0.4, "seasons": 5, "episodes": 10, "added": 20,
        "movies_folder": "", "shows_folder": "", "search": "",
        "mix": {
            "mkv-h264-aac": 16, "mkv-h264-ac3": 12, "mkv-h264-eac3": 16, "mkv-h264-dts": 8, "mkv-h264-flac": 2,
            "mkv-hevc-aac": 8, "mkv-hdr-eac3": 6, "mkv-hdr-truehd": 4, "mkv-av1-opus": 3,
            "mp4-h264-aac": 14, "mp4-h264-eac3": 3, "mp4-hevc-aac": 3, "ts-h264-ac3": 2, "avi-mpeg4-mp3": 3,
        },
    },
    "browsing": {"requests": 50, "posters": 60, "connections": 16, "seconds": 8},
    "films": {"source": "blender", "minutes": 20},
    "playback": {"runs": 5},
    "streaming": {"viewers": 8, "streams": [1, 4], "seconds": 8},
    "transcoding": {"streams": [1, 2, 4], "seconds": 15, "quality": True},
    "idle": {"settle": 60, "seconds": 30},
    "server": {},
}
PROFILES = {
    "quick": {
        "rounds": 1,
        "library": {"videos": 500},
        "films": {"source": "generated", "minutes": 4},
        "browsing": {"requests": 20, "seconds": 4},
        "playback": {"runs": 3},
        "streaming": {"seconds": 4},
        "transcoding": {"streams": [1, 2], "seconds": 8},
        "idle": {"settle": 30, "seconds": 15},
    },
    "standard": {},
    "large": {"library": {"videos": 20000}, "limits": {"scan": "3h"}},
}
SERVER_KEYS = {"type": str, "name": str, "image": str, "env": dict, "docker_args": list}


class ConfigError(Exception):
    pass


def seconds(said):
    """A time such as "90s", "5m" or "1h", in seconds."""
    found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(s|m|h)?", str(said).strip())
    if not found:
        raise ConfigError(f"{said!r} isn't a time: write it like 90s, 5m or 1h")
    return float(found[1]) * {"s": 1, "m": 60, "h": 3600, None: 1}[found[2]]


def merge(base, changes, where=""):
    """`base` with `changes` over it. A setting that isn't known is refused, as a misspelled one would go unseen."""
    for name, value in changes.items():
        path = f"{where}{name}"
        if name not in base:
            raise ConfigError(f"There is no setting {path!r}")
        known = base[name]
        if path == "server":
            check_servers(value)
            base[name] = {**known, **value}
        elif path == "library.mix":
            unknown = set(value) - set(LIBRARY_KINDS)
            if unknown:
                raise ConfigError(f"library.mix: no such kind: {', '.join(sorted(unknown))}. "
                                  f"There are {', '.join(LIBRARY_KINDS)}")
            base[name] = dict(value)
        elif isinstance(known, dict):
            if not isinstance(value, dict):
                raise ConfigError(f"{path} is a table of settings")
            merge(known, value, f"{path}.")
        elif isinstance(known, float) and isinstance(value, (int, float)) and not isinstance(value, bool):
            base[name] = float(value)
        elif type(value) is not type(known):
            raise ConfigError(f"{path} should be like {known!r}, not {value!r}")
        else:
            base[name] = value
    return base


def check_servers(servers):
    for name, said in servers.items():
        if not re.fullmatch(NAME, name):
            raise ConfigError(f"[server.{name}]: a server's name has small letters, digits and dashes")
        if not isinstance(said, dict):
            raise ConfigError(f"[server.{name}] is a table of settings")
        for key, value in said.items():
            if key not in SERVER_KEYS:
                raise ConfigError(f"There is no setting 'server.{name}.{key}'")
            if not isinstance(value, SERVER_KEYS[key]):
                raise ConfigError(f"server.{name}.{key} should be a {SERVER_KEYS[key].__name__}")


def in_bytes(memory):
    """"4g" or "512m", as Docker takes them."""
    return int(memory[:-1]) * 1024 ** {"m": 2, "g": 3}[memory[-1]]


def parse_change(said):
    """`library.videos=500` from the command line, as a table."""
    path, equals, value = said.partition("=")
    if not equals:
        raise ConfigError(f"--set takes setting=value, not {said!r}")
    try:
        value = tomllib.loads(f"value = {value}")["value"]
    except tomllib.TOMLDecodeError:
        pass  # Words without quotes.
    for name in reversed(path.strip().split(".")):
        value = {name: value}
    return value


SHORT = {"servers": "--servers", "tests": "--tests", "rounds": "--rounds", "library.videos": "--videos"}
WHOLE = re.compile(r"library\.mix|server\.[^.]+")
"""Tables that a setting replaces as a whole."""
OWN = re.compile(r"library\.(\w+_folder|search)|server\..+\.(env|docker_args)")
"""Settings that can hold what is nobody else's business."""


def command(config):
    """The command that runs the benchmark with these settings again, from the profile that is nearest to them. In place of
    what is the tester's own, such as a folder, it has three dots."""
    def leaves(table, path=""):
        for name, value in table.items():
            at = f"{path}{name}"
            if isinstance(value, dict) and not WHOLE.fullmatch(at):
                yield from leaves(value, f"{at}.")
            else:
                yield at, value

    def written(path, value):
        if OWN.fullmatch(path):
            return "..."
        if isinstance(value, dict):
            return "{" + ", ".join(f"{name} = {written(f'{path}.{name}', part)}" for name, part in value.items()) + "}"
        return json.dumps(value, ensure_ascii=False)

    def words(profile):
        usual, said = dict(leaves(load(profile=profile))), [] if profile == "standard" else ["-p", profile]
        for path, value in leaves(config):
            if path in usual and usual[path] == value:
                continue
            if path in SHORT:
                said += [SHORT[path], ",".join(value) if isinstance(value, list) else str(value)]
            else:
                said += ["--set", f"{path}={written(path, value)}"]
        return said

    return shlex.join(["./bench", "run", *min(map(words, PROFILES), key=len)])


def load(path=None, profile="standard", changes=()):
    """The defaults, then the profile, then the file, then the command line."""
    config = copy.deepcopy(DEFAULTS)
    if profile not in PROFILES:
        raise ConfigError(f"There is no profile {profile!r}. There are {', '.join(PROFILES)}")
    merge(config, copy.deepcopy(PROFILES[profile]))
    if path:
        try:
            with open(path, "rb") as file:
                merge(config, tomllib.load(file))
        except FileNotFoundError:
            raise ConfigError(f"There is no {path}") from None
        except tomllib.TOMLDecodeError as error:
            raise ConfigError(f"{path}: {error}") from None
    for change in changes:
        merge(config, parse_change(change) if isinstance(change, str) else change)
    check(config)
    return config


def check(config):
    def need(condition, says):
        if not condition:
            raise ConfigError(says)

    need(config["servers"], "No servers to test")
    need(len(set(config["servers"])) == len(config["servers"]), "A server is named twice")
    for name in config["servers"]:
        kind = config["server"].get(name, {}).get("type", name)
        need(kind not in BROKEN, f"adapters/{kind}.py can't be used. {BROKEN.get(kind)}")
        need(kind in SERVERS, f"There is no server {name!r}. There are {', '.join(sorted(SERVERS))}, and each "
                              "[server.<name>] with a `type` of those. ./bench new {name} adds one")
    need(config["tests"], "No tests to run")
    for test in config["tests"]:
        need(known(test), f"There is no test {test!r}. There are {', '.join(TESTS)}, and their parts: ./bench list")
    for name in ("scan", "background", "start"):
        seconds(config["limits"][name])
    need(re.fullmatch(r"\d+[mg]", config["limits"]["memory"]), "limits.memory should be like 4g or 512m")
    need(config["rounds"] > 0 and config["limits"]["cpus"] > 0, "rounds and limits.cpus start at 1")
    need(config["films"]["source"] in ("blender", "generated"), 'films.source is "blender" or "generated"')
    need(2 <= config["films"]["minutes"] <= 240, "films.minutes is from 2 to 240")
    for table, names in {
        "library": ("videos", "seasons", "episodes"), "browsing": ("requests", "posters", "seconds"), "playback": ("runs",),
        "streaming": ("viewers", "seconds"), "transcoding": ("seconds",), "idle": ("settle", "seconds"),
    }.items():
        for name in names:
            need(config[table][name] > 0, f"{table}.{name} starts at 1")
    need(config["browsing"]["connections"] >= 4, "browsing.connections starts at 4")
    for table in ("streaming", "transcoding"):
        streams = config[table]["streams"]
        need(streams and all(type(count) is int and count > 0 for count in streams),
             f"{table}.streams is how many at once, such as [1, 4]")
    library = config["library"]
    own = bool(library["movies_folder"] or library["shows_folder"])
    need("library.new" not in config["tests"] or (library["added"] and not own),
         "library.new needs a made library and library.added above 0: nothing is added to your own")
    if not needs_library(config["tests"]):
        return
    if own:
        need(library["movies_folder"], "A library of your own needs library.movies_folder: browsing is tested with it")
        for name in ("movies_folder", "shows_folder"):
            need(not library[name] or os.path.isdir(os.path.expanduser(library[name])),
                 f"library.{name}: there is no folder {library[name]}")
    else:
        need(all(isinstance(share, int) and share >= 0 for share in library["mix"].values())
             and sum(library["mix"].values()) > 0, "library.mix: shares are whole numbers")
        need(0 < library["movies"] <= 1, "library.movies is a share, above 0 and up to 1")
        movies, shows = plan(library["videos"], library["movies"], library["seasons"], library["episodes"])
        posters = config["browsing"]["posters"]
        need(movies >= max(posters, 20), f"The library would have {movies} movies, and browsing is tested with "
                                         f"{max(posters, 20)}: ask for more videos, or a larger share of movies")
        need(movies + shows <= MOST_TITLES, f"There are names for {MOST_TITLES:,} titles, not {movies + shows:,}")
