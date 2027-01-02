"""What a run measured, as the reports show it."""

import json
import re
import statistics

from .config import command
from .measures import MEASURES, PLAY_NAMES, PLAYS, SECTIONS, measure, play_of, shown
from .method import METHOD
from .servers import BUILT_IN
from .tests import described, needs_films, needs_library

SLOW, BUSY, BESIDE, OTHERS = 0.85, 0.3, 0.2, 0.5
"""Below the first, the cores were slowed down by something else. Above the second, a computer is busy before it starts.
Above the third, other programs had that share of it during a test, and above the last, other containers that many cores."""


class Results:
    def __init__(self, folder):
        with open(f"{folder}/environment.json") as file:
            self.environment = json.load(file)
        with open(f"{folder}/results.jsonl") as file:
            self.lines = [json.loads(line) for line in file]
        names = [said["name"] for said in self.environment["servers"].values()]
        self.servers = {key: said["name"] if names.count(said["name"]) == 1 else f"{said['name']} ({key})"
                        for key, said in self.environment["servers"].items()}
        self.values = {}
        for line in self.lines:
            if line["value"] is not None and measure(line["measure"]):
                self.values.setdefault(line["measure"], {}).setdefault(line["server"], []).append(line["value"])

    # What was measured

    def details(self, name, server):
        return [line["detail"] for line in self.lines
                if line["measure"] == name and line["server"] == server and "detail" in line]

    def version(self, server):
        return next((line["value"] for line in self.lines
                     if line["measure"] == "version" and line["server"] == server and line["value"]), "")

    def median(self, name, server):
        values = self.values.get(name, {}).get(server)
        return statistics.median(values) if values else None

    def spread(self, name, server):
        """The lowest, the highest and how many, where there are several."""
        values = self.values.get(name, {}).get(server, [])
        return (min(values), max(values), len(values)) if len(values) > 1 else None

    def most(self, name):
        """The largest figure that any server had."""
        return max((max(values) for values in self.values.get(name, {}).values()), default=0)

    def names(self, section):
        """The section's measures that were taken, in the order they are explained in."""
        found = [name for name in self.values if measure(name).section == section]
        fixed, plays = list(MEASURES), list(PLAY_NAMES)

        def place(name):
            if name in fixed:
                return (1 if section != "Transcoding" else 9, fixed.index(name), 0, 0)
            what, play, *count = name.split(".")
            first = plays.index(play)
            if section == "Playback":
                return (0, first, list(PLAYS).index(what), 0)
            if section == "Resources":
                # After the others of its kind: memory before the processor, and that before the disk.
                return (1, fixed.index("use.memory.direct" if what == "memory" else "use.cores.direct"), first + 1, int(count[0]))
            return (2, first, ("speed", "cost").index(what), int(count[0]))
        return sorted(found, key=place)

    def headline(self):
        return [name for section in SECTIONS for name in self.names(section) if measure(name).headline]

    def wrong(self, server):
        """{play: what was wrong with it}, of what it sent that wasn't what was asked for."""
        found = {}
        for line in self.lines:
            if line["server"] == server and line["measure"].startswith("served."):
                for problem in line["detail"]["problems"]:
                    its = found.setdefault(line["measure"].partition(".")[2], [])
                    its += [problem] if problem not in its else []
        return found

    def odd(self, name, server):
        """Why this figure can't be compared with the others, or `None`."""
        problems = self.wrong(server).get(play_of(name))
        return "; ".join(problems) if problems else None

    def remark(self, name, server):
        """What to read with this figure, or `None`."""
        return next((why for pattern, why in self.words(server, "remarks", {}).items() if re.fullmatch(pattern, name)), None)

    def words(self, server, which, otherwise):
        """What a server's adapter says of it: its `notes` or `remarks`. As long as the method is the same, a server is set up as
        today and today's words are the better ones. Otherwise, and of an adapter that the tester changed, it's what was noted."""
        said = self.environment["servers"][server]
        if said.get("type") in BUILT_IN and self.environment.get("method", 1) == METHOD and not self.environment.get("changed"):
            return getattr(BUILT_IN[said["type"]], which)
        return said.get(which, otherwise)

    def beside(self, name, server):
        """That other programs were busy while this was measured, and in how many of the rounds, or `None`."""
        rounds, found = self.rounds(server), {line["round"] for line in self.paces(server, step_of(name)) if self.crowded(line)}
        if not found:
            return None
        when = f"in {len(found)} of {len(rounds)} rounds" if len(rounds) > 1 else "during this test"
        return f"other programs were using the processor {when}, which can make a result worse"

    def caveats(self, name, server):
        """What has to be read with a figure: [(mark, why)]. A figure with a † can't be compared with the others."""
        odd = self.odd(name, server)
        return [(mark, why) for mark, why in (("†", odd and f"{odd}, so don't compare this result"), ("*", self.remark(name, server)),
                                              ("*", self.beside(name, server))) if why]

    def mark(self, name, server):
        """What stands behind a figure that has something said of it."""
        return "".join(f" {mark}" for mark in dict.fromkeys(mark for mark, _ in self.caveats(name, server)))

    def footnotes(self, names):
        """What the marks of these figures mean: [(mark, servers' keys, why)], with the servers of which the same is said together."""
        found = {}
        for name in names:
            for server in self.servers:
                if self.median(name, server) is None:
                    continue
                for mark, why in self.caveats(name, server):
                    if server not in found.setdefault((mark, why), []):
                        found[mark, why].append(server)
        return sorted(((mark, servers, why) for (mark, why), servers in found.items()), key=lambda note: note[0] == "*")

    def sent(self, play, server):
        """What the server sent: of the first round where something was wrong with it, or of the first of all."""
        every = self.details(f"served.{play}", server)
        return next((said for said in every if said["problems"]), every[0] if every else None)

    # What was asked for

    def videos(self, server):
        """How many videos the server had to work on: of a library of one's own, those that it found."""
        if not self.own():
            return self.environment["config"]["library"]["videos"]
        return max((said["count"] for said in self.details("scan.listed", server)), default=0)

    def tests(self):
        return self.environment["config"]["tests"]

    def own(self):
        library = self.environment["config"]["library"]
        return bool(library["movies_folder"] or library["shows_folder"])

    def rounds(self, server):
        """The rounds in which the server was tested to the end. A run can have been stopped in the middle of one."""
        return sorted({line["round"] for line in self.lines if line["measure"] == "finished" and line["server"] == server})

    # What to know of it

    def errors(self):
        return [line for line in self.lines if line["measure"] in ("error", "scan.cut_off")]

    def problems(self):
        """[(server, what a reader should know before anything else)]"""
        found = []
        for line in self.errors():
            said = line.get("detail", {})
            what = " ".join(str(said[key]) for key in ("step", "play", "streams") if said.get(key)) or line["measure"]
            who = "The benchmark" if said.get("tool") else self.servers[line["server"]]
            found.append((who, f"round {line['round']}, {what}: {said.get('error', 'cut off')}"))
        if stopped := [server for key, server in self.servers.items() if len(self.rounds(key)) < self.environment["config"]["rounds"]]:
            found.append(("The run", f"it was stopped early, so some rounds are missing for {', '.join(stopped)}"))
        most = max(map(self.videos, self.servers))
        for key, server in self.servers.items():
            if self.environment["servers"][key].get("own"):
                found.append((server, "its adapter is the tester's own, so nobody else has checked that it's tested in the same way as "
                                      "the others"))
            if self.environment["servers"][key].get("emulated"):
                found.append((server, "its image is made for another type of processor and was emulated on this one, which makes it "
                                      "several times slower"))
            unread = [said for said in self.details("scan.done", key) if said.get("unread")]
            if unread:
                found.append((server, f"it said that its scan was finished before it had read every file: {unread[0]['unread']} of "
                                      f"the {unread[0].get('looked_at', 100)} that were checked were missing"))
            if any(said.get("unfinished") for said in self.details("scan.quiet", key)):
                found.append((server, "its background work after a scan took longer than the benchmark waits for it (limits."
                                      "background), so that time and the scan's processor time are higher than shown"))
            if self.own() and self.videos(key) < most and self.details("scan.listed", key):
                found.append((server, f"it found {self.videos(key):,} videos, while another server found {most:,}"))
            found += [(server, f"{problem}, so its results for “{PLAY_NAMES[play]}” can't be compared")
                      for play, problems in self.wrong(key).items() for problem in problems]
        full = sorted({measure(line["measure"]).title for line in self.lines
                       if line.get("detail", {}).get("generator_full") and measure(line["measure"])})
        if full:
            found.append(("The load generator", f"it reached its own limit, so some servers may be faster than shown: {', '.join(full)}"))
        found += [("The computer", said) for said in self.disturbed()]
        if not self.environment["load_generator_apart"]:
            found.append(("The load generator", "it had to share the servers' processor cores, which affects every result"))
        for key, server in self.servers.items():
            steps = sorted({" ".join(filter(None, (said["step"], said["play"]))) for said in self.details("restless", key)})
            if steps:
                found.append((server, "it was still busy with work of its own two minutes after the test before, so it had less of "
                                      f"the processor for these: {', '.join(map(called, steps))}"))
        if described(self.tests()) != "all":
            found.append(("Some of the tests", f"{described(self.tests())}. Only compare this with runs of the same tests"))
        rounds = self.environment["config"]["rounds"]
        if rounds < 3:
            found.append(({1: "One round", 2: "Two rounds"}[rounds], "only large differences mean something. Three rounds "
                          "show which of the small ones are real"))
        return found

    def paces(self, server=None, step=None):
        """How fast the computer was around each step, and what else it did then."""
        return [line for line in self.lines if line["measure"] == "pace" and server in (None, line["server"]) and step in (None, line["detail"]["step"])]

    def many(self):
        """How many cores other programs have to use before a test counts as disturbed."""
        return BESIDE * self.environment.get("cores", self.environment["docker_cores"])

    def crowded(self, line):
        """Whether something else was using the processor during a step. A slow disk isn't told apart from a server that writes much."""
        return line["value"] < SLOW * self.pace() or line["detail"]["others"] > OTHERS or line["detail"].get("beside", 0) > self.many()

    def pace(self):
        """How fast the cores are when nothing slows them down."""
        if not hasattr(self, "fast"):
            paces = [line["value"] for line in self.paces()]
            self.fast = usual(paces) if paces else 1
        return self.fast

    def disturbed(self):
        """What else the computer did meanwhile, and during which tests."""
        said = []
        if self.environment.get("load", 0) > BUSY:
            said.append("other programs were busy when the run began")
        paces, most, many = self.paces(), self.pace(), self.many()
        disks = [line["detail"]["disk"] for line in paces if "disk" in line["detail"]]
        # On Linux, Docker's counters are those of the whole computer.
        where = "" if self.environment["host"] == "Linux" else " in Docker"
        for what, slow in (
            ("its processor was at least 15% slower than usual, as when other programs run or it gets hot, so these servers may be "
             "faster than shown", lambda line: line["value"] < SLOW * most),
            (f"something else{where} was using the processor, so these servers may be faster than shown", lambda line: line["detail"]["others"] > OTHERS),
            (f"other programs were using more than {many:.0f} of its cores, so these servers may be faster than shown",
             lambda line: line["detail"].get("beside", 0) > many),
            ("its disk was several times slower than usual for a small write, as when other programs, or the server itself, write a lot. "
             "These servers may be faster than shown", lambda line: slow_disk(line["detail"].get("disk", 0), disks)),
        ):
            steps = {}
            for line in paces:
                if slow(line):
                    steps.setdefault(self.servers[line["server"]], []).append(line["detail"]["step"])
            if steps:
                said.append(f"{what}. " + "; ".join(f"{server}: {', '.join(dict.fromkeys(map(called, its)))}" for server, its in steps.items()))
        return said

    def versions(self):
        """[(name, version, image, digest)]"""
        return [(said["name"], self.version(key), said["image"], said["digest"])
                for key, said in self.environment["servers"].items()]

    def facts(self):
        said = self.environment
        config = said["config"]
        library, films = config["library"], config["films"]
        needed = needs_library(self.tests()), needs_films(self.tests())
        return {
            "Computer": f"{said['processor']}, {said['architecture']}, {'macOS' if said['host'] == 'Darwin' else said['host']}",
            "Docker": f"{said['docker']} on {said['system']}, {said['docker_cores']} cores, {said['docker_memory'] / 1e9:.0f} GB",
            "Each server": f"{config['limits']['cpus']} cores and {size(config['limits']['memory'])} of memory, one at a time",
            "Load generator": "on its own processor cores" if said["load_generator_apart"] else "on the same cores as the servers",
            "Tests": described(self.tests()),
            "Library": "none, as no test needed one" if not needed[0] else f"{max(map(self.videos, self.servers)):,} videos of the tester's own"
                       if self.own() else f"{library['videos']:,} generated videos",
            "Test movies": {"blender": "Tears of Steel and Big Buck Bunny", "generated": "generated ones"}[films["source"]]
                     + f", {films['minutes']} minutes" if needed[1] else "none, as no test needed them",
            "Rounds": str(config["rounds"]),
            "Command": said.get("command") or command(config),
            "Run": said.get("started", said["date"]) + (f", took {shown(said['minutes'] * 60, 's').removesuffix(' 0 s')}" if said.get("minutes") else ""),
            "Benchmark": self.benchmark(),
            "Tools": ", ".join(f"{name} {version}" for name, version in said.get("tools", {}).items()) or "not noted",
        }

    def benchmark(self):
        """Which code measured this."""
        said = self.environment
        return ", ".join(filter(None, (
            f"version {said['benchmark']}", said["commit"] and f"commit {said['commit'][:12]}",
            said.get("changed") and "changed by the tester", f"method {said.get('method', 1)}")))

    def notes(self):
        """What's special about each server that was tested, once each."""
        return list(dict.fromkeys(note for server in self.servers for note in self.words(server, "notes", ())))

    def summary(self):
        return {
            "environment": self.environment,
            "versions": {server: self.version(server) for server in self.servers},
            "measures": {name: {
                "title": measure(name).title, "unit": measure(name).unit, "more_is_better": measure(name).more_is_better,
                "servers": {server: {
                    "median": statistics.median(values), "lowest": min(values), "highest": max(values), "times": len(values),
                    **({"not_the_same_work": self.odd(name, server)} if self.odd(name, server) else {}),
                } for server, values in by_server.items()},
            } for name, by_server in self.values.items()},
            "errors": [{"server": line["server"], "round": line["round"], **line.get("detail", {})}
                       for line in self.errors()],
        }


def called(step):
    """A step of a run as people call it: "streams hdr 2" is "4K HDR to 1080p with 2 streams"."""
    name, *more = step.split()
    if name in ("playback", "streams") and more and more[0] in PLAY_NAMES:
        its = {"direct": "original file", "remux": "sound converted"}.get(more[0], PLAY_NAMES[more[0]])
        count = f" with {more[1]} stream{'s' if more[1] != '1' else ''}" if more[1:] else ""
        return f"{its}{count}" if name == "streams" else f"playback ({its})"
    return {"browse": "browsing", "browse_busy": "browsing while transcoding", "browse_many": "browsing by many", "add": "new movies", "idle": "at rest",
            "direct_stream": "sending the original file", "start fresh": "first start", "start again": "restart", "start library": "restart with a library",
            "warm_up": "warm-up"}.get(step, step)


def step_of(name):
    """The step of a run that a figure is taken in, if a busy computer makes that figure worse, or "". Sizes stay as they are."""
    if measure(name).unit in ("bytes", "VMAF"):
        return ""
    what, *more = name.split(".")
    if what in ("start", "buffer", "seek", "resume"):
        return f"playback {more[0]}"
    if what in ("speed", "cost", "cores"):
        return f"streams {more[0]} {more[1]}"
    if what == "startup":
        return {"fresh": "start fresh", "again": "start again"}.get(more[0], "start library")
    if what == "use":
        return {"scan": "scan", "direct": "direct_stream"}.get(more[1], "browse_many")
    return {"posters": "browse", "busy": "browse_busy", "load": "browse_many", "direct": "direct_stream"}.get(what, what)


def span(low, high):
    """ "6.1 to 13 ms": the unit once, where both have the same."""
    one, other = (re.fullmatch(r"([\d.,]+)(\D*)", said) for said in (low, high))
    return f"{one[1] if one and other and one[2] == other[2] else low} to {high}"


def rate(results, name, server):
    """The bitrate that a picture took, in words: one can be better for no other reason than that more was sent."""
    rates = [said["kbps"] for said in results.details(name, server) if said.get("kbps")] if name == "quality.transcode" else []
    return f"at {statistics.median(rates) / 1000:.1f} Mbit/s" if rates else ""


def slow_disk(wait, waits):
    """Whether a small write took far longer than it mostly does here, in milliseconds: a slow disk that is always that
    slow is the computer's own."""
    return wait > 10 and wait > 4 * sorted(waits)[len(waits) // 4]


def usual(paces):
    """What the cores mostly do when nothing slows them down: most of the slow moments are below it, and no single quick
    one is above it."""
    return sorted(paces)[int(len(paces) * 0.75)]


def size(said):
    """ "4g" as people write it."""
    return said.upper().replace("G", " GB").replace("M", " MB")


def figure(results, name, server):
    """A figure as a table shows it, with its spread: ("4.33 s", "4.10 to 4.60 s")."""
    unit, median, spread, most = measure(name).unit, results.median(name, server), results.spread(name, server), results.most(name)
    return shown(median, unit, most), span(shown(spread[0], unit, most), shown(spread[1], unit, most)) if spread else ""
