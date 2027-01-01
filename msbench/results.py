"""What a run measured, as the reports show it."""

import json
import statistics

from .config import command
from .measures import MEASURES, PLAY_NAMES, PLAYS, SECTIONS, measure, play_of, shown
from .servers import BUILT_IN
from .tests import described, needs_films, needs_library

SLOW, BUSY, BESIDE = 0.85, 0.3, 0.2
"""Below the first, the cores were slowed down by something else. Above the second, a computer is busy before it starts.
Above the third, other programs had that share of it during a test."""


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
        said = self.environment["servers"][server]
        # Results from before there were remarks have those of today.
        known = said["remarks"] if "remarks" in said else getattr(BUILT_IN.get(said["type"]), "remarks", {})
        return known.get(name)

    def mark(self, name, server):
        """What stands behind a figure that has something said of it."""
        return (" †" if self.odd(name, server) else "") + (" *" if self.remark(name, server) else "")

    def footnotes(self, names):
        """What the marks of these figures mean: [(mark, servers, why)], with the servers of which the same is said together."""
        found = {}
        for name in names:
            for server, called in self.servers.items():
                if self.median(name, server) is None:
                    continue
                for mark, why in (("†", self.odd(name, server)), ("*", self.remark(name, server))):
                    if why and called not in found.setdefault((mark, why), []):
                        found[mark, why].append(called)
        return [(mark, servers, why) for (mark, why), servers in found.items() if servers]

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
            found.append(("The run", "it was stopped before its end, so there are fewer rounds, or none, of "
                          f"{', '.join(stopped)}"))
        most = max(map(self.videos, self.servers))
        for key, server in self.servers.items():
            if self.environment["servers"][key].get("own"):
                found.append((server, "its adapter is the tester's own, so nobody else has seen whether it is asked for the same as "
                                      "the others"))
            if self.environment["servers"][key].get("emulated"):
                found.append((server, "its image is for another kind of processor, and was run as if this were one, which makes "
                                      "it several times slower than it is"))
            unread = [said for said in self.details("scan.done", key) if said.get("unread")]
            if unread:
                found.append((server, f"it said its scan was over with files it hadn't read yet: {unread[0]['unread']} of "
                                      f"the {unread[0].get('looked_at', 100)} that were looked at"))
            if any(said.get("unfinished") for said in self.details("scan.quiet", key)):
                found.append((server, "it was still at work when the time for background work after a scan was over (limits."
                                      "background), so that work, and the scan's processor time, are more than the figures say"))
            if self.own() and self.videos(key) < most and self.details("scan.listed", key):
                found.append((server, f"it found {self.videos(key):,} videos, where another found {most:,}"))
            found += [(server, f"{PLAY_NAMES[play]}: {problem}, so those figures can't be compared")
                      for play, problems in self.wrong(key).items() for problem in problems]
        full = sorted({measure(line["measure"]).title for line in self.lines
                       if line.get("detail", {}).get("generator_full") and measure(line["measure"])})
        if full:
            found.append(("The load generator", f"it was as busy as it could be, so a server may be able to do more: {', '.join(full)}"))
        found += [("The computer", said) for said in self.disturbed()]
        if not self.environment["load_generator_apart"]:
            found.append(("The load generator", "it had to share the servers' cores, which changes every figure"))
        for key, server in self.servers.items():
            steps = sorted({" ".join(filter(None, (said["step"], said["play"]))) for said in self.details("restless", key)})
            if steps:
                found.append((server, "it was still at work on something of its own two minutes after what came before, so these "
                                      f"had less of the processor: {', '.join(steps)}"))
        if described(self.tests()) != "all":
            found.append(("Some of the tests", f"{described(self.tests())}. Only runs with the same tests can be compared"))
        rounds = self.environment["config"]["rounds"]
        if rounds < 3:
            found.append(({1: "One round", 2: "Two rounds"}[rounds], "only large differences say something. With three, "
                          "it shows which of the small ones come back"))
        return found

    def disturbed(self):
        """What else the computer did meanwhile, and during which tests."""
        said = []
        if self.environment.get("load", 0) > BUSY:
            said.append("other programs were busy on it as the run began")
        paces = [line for line in self.lines if line["measure"] == "pace"]
        most = usual([line["value"] for line in paces]) if paces else 1
        disks = [line["detail"]["disk"] for line in paces if "disk" in line["detail"]]
        # On Linux, Docker's counters are those of the whole computer.
        where = "" if self.environment["host"] == "Linux" else " in Docker"
        many = BESIDE * self.environment.get("cores", self.environment["docker_cores"])
        for what, slow in (
            ("it was at least 15% slower than usual, as when other programs run or it is hot, so these servers seem slower than "
             "they are", lambda line: line["value"] < SLOW * most),
            (f"something else{where} was at work, so these servers had less of it", lambda line: line["detail"]["others"] > 0.5),
            (f"other programs had more than {many:.0f} of its cores, so these servers may seem slower than they are",
             lambda line: line["detail"].get("beside", 0) > many),
            ("its disk took several times longer than usual for a small write, as when other programs write much. Databases wait "
             "for those, so these servers may seem slower than they are", lambda line: slow_disk(line["detail"].get("disk", 0), disks)),
        ):
            steps = {}
            for line in paces:
                if slow(line):
                    steps.setdefault(self.servers[line["server"]], []).append(line["detail"]["step"])
            if steps:
                said.append(f"{what}: " + "; ".join(f"{server} ({', '.join(dict.fromkeys(its))})" for server, its in steps.items()))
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
            "Computer": f"{said['processor']}, {said['architecture']}, {said['host']}",
            "Docker": f"{said['docker']} on {said['system']}, {said['docker_cores']} cores, {said['docker_memory'] / 1e9:.0f} GB",
            "Each server": f"{config['limits']['cpus']} cores and {size(config['limits']['memory'])} of memory, one at a time",
            "Load generator": "on cores of its own" if said["load_generator_apart"] else "on the servers' cores",
            "Tests": described(self.tests()),
            "Library": "none, as no test needed it" if not needed[0] else f"the tester's own, {max(map(self.videos, self.servers)):,} videos"
                       if self.own() else f"{library['videos']:,} made videos",
            "Films": {"blender": "Tears of Steel and Big Buck Bunny", "generated": "generated"}[films["source"]]
                     + f", {films['minutes']} minutes" if needed[1] else "none, as no test needed them",
            "Rounds": str(config["rounds"]),
            "Command": said.get("command") or command(config),
            "Run": said.get("started", said["date"]) + (f", {said['minutes']} minutes" if "minutes" in said else ""),
            "Benchmark": self.benchmark(),
            "Tools": ", ".join(f"{name} {version}" for name, version in said.get("tools", {}).items()) or "not noted",
        }

    def benchmark(self):
        """Which code measured this."""
        said = self.environment
        return ", ".join(filter(None, (
            f"version {said['benchmark']}", said["commit"] and f"commit {said['commit'][:12]}",
            said.get("changed") and "with changes of the tester's own", f"method {said.get('method', 1)}")))

    def notes(self):
        """What's special about each server that was tested, once each."""
        return list(dict.fromkeys(note for server in self.environment["servers"].values() for note in server["notes"]))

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
    """A figure as a table shows it, with its spread: ("4.33 s", "4.10 s to 4.60 s")."""
    unit, median, spread = measure(name).unit, results.median(name, server), results.spread(name, server)
    apart = [f"{shown(spread[0], unit)} to {shown(spread[1], unit)}"] if spread else []
    if name == "quality.transcode":
        # A picture can be better for no other reason than that more was sent.
        rates = [said["kbps"] for said in results.details(name, server) if said.get("kbps")]
        apart += [f"at {statistics.median(rates) / 1000:.1f} Mbit/s"] if rates else []
    return shown(median, unit), ", ".join(apart)
