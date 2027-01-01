"""One run: every server, started from nothing, through the same steps, with the same limits."""

import datetime
import fcntl
import json
import os
import platform
import re
import subprocess
import tempfile
import threading
import time

from . import VERSION
from .config import command, seconds
from .docker import LABEL, PREFIX, DockerError, docker, exec_json, has_image, info
from .media import KINDS as LIBRARY_KINDS
from .media import SEARCHES, films_folder, library_folder, warm_up_folder
from .method import METHOD
from .player import KINDS
from .results import BESIDE, BUSY, SLOW, slow_disk, usual
from .servers import SERVERS
from .tests import chosen, needs_films, needs_library, plays

LOAD, PACE = f"{PREFIX}-load", f"{PREFIX}-pace"
INSIDE, OUTSIDE = f"{PREFIX}-net", f"{PREFIX}-internet"
MEDIA = f"{PREFIX}-media"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Entry:
    """A server to test: one of those known, as the settings change it."""

    def __init__(self, name, said):
        self.key = name
        self.type = SERVERS[said.get("type", name)]
        self.name = said.get("name") or (self.type.name if name == self.type.kind else name)
        self.image = said.get("image", self.type.image)
        self.env = {**self.type.env, **said.get("env", {})}
        self.docker_args = [*self.type.docker_args, *said.get("docker_args", [])]
        self.container = f"{PREFIX}-{name}"

    def pull(self, say=print):
        """Every server in its newest version, and not in the one that this computer happens to have. A server of one's
        own is as it was built here: another's image could have the same name where Docker looks for it."""
        here = has_image(self.image)
        if self.type.own and here:
            return
        say(f"Looking for the newest {self.image}")
        try:
            docker("pull", "-q", self.image)
        except DockerError as error:
            # Without the internet, or an image that was built here.
            if not here:
                raise DockerError(f"{error}. Build it first: docker build -t {self.image} <its folder>"
                                  if self.type.own else str(error)) from None
            say("  It can't be pulled: the one that is here is used")

    def volumes(self):
        return {folder: f"{self.container}-data{number}" for number, folder in enumerate(self.type.data)}


class Run:
    def __init__(self, config, folder, say=print):
        self.config, self.folder, self.say = config, folder, say
        self.entries = [Entry(name, config["server"].get(name, {})) for name in config["servers"]]
        self.limits = {name: seconds(config["limits"][name]) for name in ("scan", "background", "start")}
        os.makedirs(f"{folder}/logs", exist_ok=True)
        self.results = open(f"{folder}/results.jsonl", "a")
        self.log = open(f"{folder}/logs/benchmark.txt", "a")
        self.entry = self.round = None
        self.began = time.monotonic()
        self.paces, self.disks, self.started = [], [], 0.0
        self.load, self.computer = busy(), Computer()

    # What everything runs in

    def prepare(self):
        self.alone = only_one()
        said = info()
        cpus = self.config["limits"]["cpus"]
        if said["NCPU"] < cpus:
            raise DockerError(f"Docker has {said['NCPU']} cores, and limits.cpus asks for {cpus}")
        self.server_cpus = f"0-{cpus - 1}"
        self.say("Building the load generator")
        docker("build", "-q", "--label", LABEL, "-t", LOAD, "-f", f"{ROOT}/docker/Dockerfile", ROOT)
        # The load generator keeps to the other cores, so that it doesn't slow down what it measures.
        others = other_cores(range(said["NCPU"]), cpus, docker(
            "run", "--rm", "--label", LABEL, "--network", "none", LOAD, "sh", "-c",
            "cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list"))
        self.apart = len(others) >= 2
        self.load_cpus = ",".join(map(str, others)) if self.apart else f"0-{said['NCPU'] - 1}"
        if not self.apart:
            self.say(f"  Docker has only {said['NCPU']} cores: the load generator shares the servers' {cpus}, which "
                     "changes the results. Fewer cores in limits.cpus avoid that.")
        if self.load > BUSY:
            self.say("  Other programs are busy on this computer, which changes the results. Close them first.")
        for entry in self.entries:
            entry.pull(self.say)
        self.emulated = {entry.key for entry in self.entries if other_processor(entry.image, said["Architecture"])}
        for network, options in ((INSIDE, ["--internal"]), (OUTSIDE, [])):
            if not docker("network", "ls", "-q", "--filter", f"name=^{network}$"):
                docker("network", "create", "--label", LABEL, *options, network)
        docker("volume", "create", "--label", LABEL, MEDIA)
        self.media()
        docker("rm", "-f", LOAD, check=False)
        docker("run", "-d", "--name", LOAD, "--label", LABEL, "--network", INSIDE, "--cpuset-cpus", self.load_cpus,
               "-v", "/sys/fs/cgroup:/hostcg:ro", "-v", f"{MEDIA}:/media",
               *(word for mount in self.own_mounts() for word in ("-v", mount)), LOAD)
        docker("rm", "-f", PACE, check=False)
        docker("run", "-d", "--name", PACE, "--label", LABEL, "--network", "none", "--cpuset-cpus", self.server_cpus, LOAD)
        for _ in range(5):
            self.pace()
        self.environment(said)

    def pace(self):
        """How fast the servers' cores are now, and how long their disk takes for a small write."""
        speed, wait = docker("exec", PACE, "python3", "-m", "msbench.pace", self.config["limits"]["cpus"]).split()
        self.paces.append(float(speed))
        self.disks.append(float(wait))
        return self.paces[-1], self.disks[-1]

    def calm(self, longest=60):
        """Waits while the cores or the disk are slowed down by something else, and says how fast they are then."""
        until, now = time.monotonic() + longest, self.pace()
        while (now[0] < SLOW * usual(self.paces) or slow_disk(now[1], self.disks)) and time.monotonic() < until:
            time.sleep(3)
            now = self.pace()
        return now

    def settled(self, age):
        """Waits until the server has run for that many seconds: some begin a few of their daily works after a start."""
        time.sleep(max(0.0, self.started + age - time.time()))

    def media(self):
        """Makes what isn't there yet, in a container that can reach the internet, which a run can't."""
        library, films = self.config["library"], self.config["films"]
        self.films = films_folder(**films)
        wanted = []
        if self.needs_films():
            wanted.append(("films", films))
        if self.needs_library():
            wanted.append(("warm-up", {}))
        self.own = bool(library["movies_folder"] or library["shows_folder"])
        self.library = None
        if self.needs_library() and not self.own:
            self.library = library_folder(library)
            wanted.append(("library", library))
        for what, options in wanted:
            self.say(f"Making the {what} videos, unless an earlier run did")
            docker("rm", "-f", f"{PREFIX}-media", check=False)
            docker("run", "--rm", "--name", f"{PREFIX}-media", "--label", LABEL, "-v", f"{MEDIA}:/media", LOAD,
                   "python3", "-m", "msbench.media", what, json.dumps(options), show=True)

    def needs_films(self):
        return needs_films(self.config["tests"])

    def needs_library(self):
        return needs_library(self.config["tests"])

    def environment(self, said):
        """What a reader has to know of the computer, and nothing that says whose it is."""
        self.about = {
            "benchmark": VERSION, **commit(), "method": METHOD, "command": command(self.config),
            "date": datetime.date.today().isoformat(),
            "started": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "processor": processor(), "architecture": said["Architecture"], "docker_cores": said["NCPU"],
            "docker_memory": said["MemTotal"], "docker": said["ServerVersion"], "system": said["OperatingSystem"],
            "kernel": said["KernelVersion"], "disk": said["Driver"], "host": platform.system(),
            "load_generator_apart": self.apart, "load": self.load, "cores": os.cpu_count() or 1, "tools": tools(),
            "config": without_folders(self.config),
            "servers": {entry.key: {
                "name": entry.name, "type": entry.type.kind, "image": entry.image,
                "digest": digest(entry.image), "notes": entry.type.notes, "remarks": entry.type.remarks,
                **({"emulated": True} if entry.key in self.emulated else {}), **({"own": True} if entry.type.own else {}),
            } for entry in self.entries},
        }
        self.keep_about()

    def keep_about(self):
        with open(f"{self.folder}/environment.json", "w") as file:
            json.dump(self.about, file, indent=2)

    # The steps

    def write(self, measure, value, detail=None):
        line = {"server": self.entry.key, "round": self.round, "measure": measure, "value": value}
        self.results.write(json.dumps(line | ({"detail": detail} if detail else {})) + "\n")
        self.results.flush()

    def job(self, step, options):
        container = docker("inspect", self.entry.container, "--format", "{{.Id}}")
        return json.dumps({"step": step, "kind": self.entry.type.kind, "host": self.entry.container,
                           "container": container, "options": options})

    def step(self, step, timeout, **options):
        """Runs a step and keeps what it measures. Whether it went well."""
        what = " ".join([step, *(str(options[name]) for name in ("play", "streams") if name in options)])
        self.log.write(f"\n== {self.entry.key}, round {self.round}: {what}\n")
        self.log.flush()
        (pace, disk), began, good, others, docker_used = self.calm(), time.monotonic(), True, 0, None
        for said in exec_json(LOAD, ["python3", "-m", "msbench.steps", self.job(step, options)], timeout, self.log):
            detail = said.get("detail")
            if said["measure"] == "others":
                others, docker_used = said["value"], detail["docker"]
                continue
            if said["measure"] == "error":
                good = False
                detail = {"step": step, **{name: options[name] for name in ("play", "streams") if name in options}, **detail}
            self.write(said["measure"], said["value"], detail)
        took = time.monotonic() - began
        beside = self.computer.beside(began, docker_used)
        after = self.pace()
        pace, disk = min(pace, after[0]), max(disk, after[1])
        self.write("pace", pace, {"step": what, "others": others, "disk": disk, **({} if beside is None else {"beside": beside})})
        share = pace / usual(self.paces)
        slow = "" if share >= SLOW else f" (this computer was {1 - share:.0%} slower than usual)"
        slow += f" (other programs had {beside:.1f} of its cores)" if (beside or 0) > BESIDE * (os.cpu_count() or 1) else ""
        slow += f" (the disk took {disk:.0f} ms for a small write)" if slow_disk(disk, self.disks) else ""
        self.say(f"  {what}: {took:.0f} s{'' if good else ', FAILED'}{slow}")
        return good

    def create(self):
        entry = self.entry
        self.remove()
        mounts = [f"{MEDIA}:/media:ro"]
        for folder, volume in entry.volumes().items():
            docker("volume", "create", "--label", LABEL, volume)
            mounts.append(f"{volume}:{folder}")
        mounts += self.own_mounts()
        docker("create", "--name", entry.container, "--label", LABEL, "--network", INSIDE,
               "--cpuset-cpus", self.server_cpus, "--memory", self.config["limits"]["memory"],
               # No swap on top of that, which would hide that it isn't enough.
               "--memory-swap", self.config["limits"]["memory"], "--shm-size", "1g",
               # Nothing outside is found, and that is said at once.
               *([] if entry.type.internet else ["--dns", "127.0.0.1"]),
               *(word for mount in mounts for word in ("-v", mount)),
               *(word for name, value in entry.env.items() for word in ("-e", f"{name}={value}")),
               *entry.docker_args, entry.image)
        if entry.type.internet:
            docker("network", "connect", OUTSIDE, entry.container)

    def own_mounts(self):
        library = self.config["library"]
        return [f"{os.path.abspath(os.path.expanduser(library[name]))}:{inside}:ro"
                for name, inside in (("movies_folder", "/own/Movies"), ("shows_folder", "/own/TV")) if library[name]]

    def start(self, measure, play=False):
        """Starts the server, with someone at the door already, who with `play` also waits until it plays. Whether it did
        start."""
        if measure:
            pace, disk = self.calm()
            self.write("pace", pace, {"step": measure.replace("startup.", "start "), "others": 0, "disk": disk})
        arguments = ["python3", "-m", "msbench.steps", self.job("start", {"limit": self.limits["start"], "play": play})]
        good = False
        for said in exec_json(LOAD, arguments, self.limits["start"] + 120 * play + 10, self.log):
            if said["measure"] == "waiting":
                docker("start", self.entry.container)
            elif said["measure"] == "ready":
                self.started = timestamp(docker("inspect", self.entry.container, "--format", "{{.State.StartedAt}}"))
                good = True
                if measure:
                    self.write(measure, said["value"] - self.started)
            elif said["measure"] == "played":
                self.write("startup.plays", said["value"] - self.started)
            else:
                self.write("error", None, {"step": "start", **said["detail"]})
                self.say("  start: FAILED")
        return good

    def setup_code(self):
        pattern = self.entry.type.setup_code
        for _ in range(50 if pattern else 0):
            said = subprocess.run(["docker", "logs", self.entry.container], capture_output=True, text=True)
            if found := re.search(pattern, said.stdout + said.stderr):
                return found[1]
            time.sleep(0.1)
        return None

    def remove(self):
        """Removes the server and its data: each round starts from nothing."""
        docker("rm", "-f", self.entry.container, check=False)
        for volume in self.entry.volumes().values():
            docker("volume", "rm", "-f", volume, check=False)

    def server(self):
        config, tests = self.config, chosen(self.config["tests"])
        timed = "startup.new" in tests
        self.create()
        if not self.start("startup.fresh" if timed else None):
            return
        if not self.step("setup", 120, code=self.setup_code()):
            return
        # Started again before the rest: some settings count from the next start.
        docker("stop", "-t", 30, self.entry.container)
        if not self.start("startup.again" if timed else None):
            return
        if not self.warm_up():
            return
        scanned = self.needs_library()
        if scanned and not self.library_steps(tests):
            self.say("  Without the library scanned, what needs it isn't tested.")
            scanned = False
        elif "idle" in tests:
            self.settled(90)
            self.step("idle", 420 + config["idle"]["seconds"], **config["idle"])
        if "startup.library" in tests and scanned:
            docker("stop", "-t", 30, self.entry.container)
            if not self.start("startup.library", play=True):
                return
        self.settled(30)
        self.play_steps(tests)

    def warm_up(self):
        folders = {}
        if self.needs_library():
            folders["Warm-up"] = warm_up_folder()
        if self.needs_films():
            folders["Films"] = self.films
        count = len(LIBRARY_KINDS) * ("Warm-up" in folders) + 3 * ("Films" in folders)
        return not folders or self.step("warm_up", 720, folders=folders, count=count, limit=300,
                                        background=self.limits["background"])

    def library_steps(self, tests):
        config, library = self.config, self.config["library"]
        folder = "/own" if self.own else self.library
        libraries = [("Movies", "movies", f"{folder}/Movies")]
        if library["shows_folder"] if self.own else library["movies"] < 1:
            libraries.append(("TV", "shows", f"{folder}/TV"))
        limit, rest = self.limits["scan"], self.limits["background"]
        self.step("files", 900, forget=[folder], keep=[])
        self.settled(30)
        if not self.step("scan", limit + rest + 120, libraries=libraries, folder=self.library, limit=limit,
                         background=rest, want=None if self.own else library["videos"]):
            return False
        self.keep_log("-scan")
        if "library.scan" in tests:
            self.disk()
        parts = [part for part in ("pages", "posters") if f"browsing.{part}" in tests]
        if parts:
            words = [library["search"]] if library["search"] else [] if self.own else SEARCHES
            self.step("browse", 900, parts=parts, search=words, shows=len(libraries) > 1, **config["browsing"])
        if "browsing.busy" in tests:
            self.step("browse_busy", 300, requests=config["browsing"]["requests"])
        if "browsing.many" in tests:
            self.step("browse_many", 600, **{name: config["browsing"][name] for name in ("connections", "seconds")})
        if "library.rescan" in tests:
            self.step("rescan", limit + 60, limit=limit)
        if "library.new" in tests and library["added"] and not self.own:
            self.step("add", 660, folder=self.library, titles=library["added"], limit=600,
                      background=self.limits["background"])
        return True

    def disk(self):
        """What the server's data takes, counted from outside."""
        mounts = [word for number, volume in enumerate(self.entry.volumes().values())
                  for word in ("-v", f"{volume}:/data/{number}:ro")]
        said = docker("run", "--rm", "--label", LABEL, "--network", "none", *mounts, LOAD, "du", "-sk", "/data")
        self.write("disk.data", int(said.split()[0]) * 1024)
        self.write("disk.image", int(docker("image", "inspect", self.entry.image, "--format", "{{.Size}}")))

    def play_steps(self, tests):
        config = self.config
        minutes = config["films"]["minutes"]
        if self.needs_films():
            self.step("files", 900, forget=[], keep=[self.films])
        for kind in KINDS:
            if f"playback.{kind}" in tests:
                length = minutes * (30 if KINDS[kind].film == "Bench Charlie" else 60)
                self.step("playback", 600, play=kind, runs=config["playback"]["runs"], length=length)
        streaming, transcoding = config["streaming"], config["transcoding"]
        if "streaming.direct" in tests:
            self.step("direct_stream", 360 + streaming["seconds"], viewers=streaming["viewers"], seconds=streaming["seconds"])
        if "streaming.remux" in tests:
            for count in streaming["streams"]:
                self.step("streams", 600, play="remux", streams=count, seconds=streaming["seconds"],
                          judge=count == streaming["streams"][0], quality=False)
        for kind in KINDS:
            if f"transcoding.{kind}" in tests:
                for count in transcoding["streams"]:
                    # The first is looked at: its speed, its cost and its picture are then of the same stream.
                    self.step("streams", 900, play=kind, streams=count, seconds=transcoding["seconds"],
                              judge=count == transcoding["streams"][0], quality=transcoding["quality"] and kind == "transcode",
                              film=f"{self.films}/Bench Alpha (2012)/Bench Alpha (2012).mp4")
        for kind in plays(tests):
            if not {f"streaming.{kind}", f"transcoding.{kind}"} & set(tests) or kind == "direct":
                self.step("served", 240, play=kind)

    def go(self):
        self.say(f"Results go to {self.folder}")
        self.prepare()
        rounds = self.config["rounds"]
        for self.round in range(1, rounds + 1):
            for self.entry in order(self.entries, self.round):
                self.say(f"{self.entry.name}, round {self.round} of {rounds} "
                         f"({(time.monotonic() - self.began) / 60:.0f} min so far)")
                try:
                    try:
                        self.server()
                    except DockerError as error:
                        self.write("error", None, {"step": "docker", "error": str(error)})
                        self.say(f"  {error}")
                    # A run that is stopped has no such line for the server it was at: that one failed nothing.
                    self.write("finished", round(time.monotonic() - self.began))
                finally:
                    self.keep_log()
                    self.remove()
        docker("rm", "-f", LOAD, PACE, check=False)
        self.computer.end()
        # Only a run that came to its end has this.
        self.about["minutes"] = round((time.monotonic() - self.began) / 60)
        self.keep_about()

    def keep_log(self, when=""):
        """What the server said, for whoever wonders about a figure. It stays on this computer."""
        name = f"{self.folder}/logs/{self.entry.key}-{self.round}{when}"
        with open(f"{name}.txt", "w") as file:
            subprocess.run(["docker", "logs", "--tail", "20000", self.entry.container], stdout=file, stderr=file)
        if self.entry.type.logs and not when:
            docker("cp", f"{self.entry.container}:{self.entry.type.logs}", name, check=False)


class Computer(threading.Thread):
    """How much of this computer is in use, looked at every second. On macOS, as Docker sees nothing there of what runs
    beside it. On Linux it sees everything, and in WSL nothing of Windows."""

    def __init__(self):
        super().__init__(daemon=True)
        self.cores, self.seen, self.process = os.cpu_count() or 1, [], None
        if platform.system() == "Darwin":
            self.process = subprocess.Popen(["iostat", "-n", "0", "-w", "1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            self.start()

    def run(self):
        for line in self.process.stdout:
            words = line.split()
            # "us sy id 1m 5m 15m", under two lines of titles. The first is of all the time since it started.
            if len(words) == 6 and words[2].isdigit():
                self.seen.append((time.monotonic(), self.cores * (100 - int(words[2])) / 100))

    def beside(self, began, docker_used):
        """How many cores other programs than Docker had since `began`, or `None` where that isn't known."""
        seen = [cores for at, cores in self.seen[1:] if at > began + 1]
        return round(max(0.0, sum(seen) / len(seen) - docker_used), 1) if seen and docker_used is not None else None

    def end(self):
        if self.process:
            self.process.kill()
            self.process.wait()


def only_one(name="msb"):
    """Holds a file for as long as this runs: two at once would slow each other down, and use the same containers."""
    file = open(os.path.join(tempfile.gettempdir(), f"{name}-{os.getuid()}.lock"), "w")
    try:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        file.close()
        raise DockerError("The benchmark is running already. Two at once would slow each other down: wait for it to end") from None
    return file


def other_processor(image, architecture):
    """Whether the image is for another processor than Docker's, which then has to act as if it were that one."""
    names = {"aarch64": "arm64", "x86_64": "amd64"}
    its = docker("image", "inspect", image, "--format", "{{.Architecture}}")
    return names.get(its, its) != names.get(architecture, architecture)


def busy():
    """How much of the computer other programs had in the last minute, before anything of this runs: 1 is all of it."""
    try:
        return round(os.getloadavg()[0] / (os.cpu_count() or 1), 2)
    except OSError:
        return 0.0


def other_cores(cores, taken, twins):
    """The cores that the load generator gets: those after the servers' first `taken`. On processors whose cores each
    count as two, the other half of a server's core isn't one of them where there are enough others. `twins`: the
    kernel's lists of which belong together, such as "0,8" or "0-1"."""
    shared = set()
    for line in twins.split():
        pair = {number for part in line.split(",") for low, _, high in [part.partition("-")]
                for number in range(int(low), int(high or low) + 1)}
        if any(number < taken for number in pair):
            shared |= pair
    others = [core for core in cores if core >= taken]
    return [core for core in others if core not in shared] if len(set(others) - shared) >= 2 else others


def digest(image):
    """What `docker pull` takes to get the very same image: its digest where it was published, or else its id."""
    said = json.loads(docker("image", "inspect", image, "--format", "{{json .}}"))
    return next((name.split("@")[1] for name in said.get("RepoDigests") or []), said["Id"])


def tools():
    """The versions of what measures."""
    said = docker("run", "--rm", "--label", LABEL, "--network", "none", LOAD, "sh", "-c",
                  "python3 --version; ffmpeg -version | head -1; apk info -e -v wrk; vmaf --version 2>&1 | head -1")
    found = {}
    for name, pattern in (("Python", r"Python ([\d.]+)"), ("FFmpeg", r"ffmpeg version (\S+)"), ("wrk", r"^wrk-([\d.]+)"),
                          ("VMAF", r"^v?(\d+\.\d+\.\d+)\S*$")):
        if match := re.search(pattern, said, re.MULTILINE):
            found[name] = match[1]
    return found


def order(entries, number):
    """Who comes when in a round. Every second round is the one before it backwards, so that after both, each has had
    the same place on average; and each such pair begins with another server."""
    turn = (number - 1) // 2 * 2 % len(entries)
    turned = entries[turn:] + entries[:turn]
    return turned if number % 2 else turned[::-1]


def timestamp(said):
    """Docker's time, which has more digits than Python reads."""
    whole, _, part = said.rstrip("Z").partition(".")
    return datetime.datetime.fromisoformat(f"{whole}+00:00").timestamp() + float(f"0.{part or 0}")


def without_folders(config):
    """The settings as they can be shared: a library's folder can have its owner's name in it."""
    library = {name: "(a library of their own)" if value and name.endswith("_folder") else value
               for name, value in config["library"].items()}
    servers = {name: {key: sorted(value) if key == "env" else value for key, value in said.items()}
               for name, said in config["server"].items()}
    return config | {"library": library, "server": servers}


def processor():
    """The processor's model."""
    if platform.system() == "Darwin":
        return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    try:
        with open("/proc/cpuinfo") as file:
            return next(line.split(":", 1)[1].strip() for line in file if line.startswith("model name"))
    except (OSError, StopIteration):
        return platform.machine()


def commit():
    """Which commit of the benchmark this is, and whether its files were changed since. Nothing where it was downloaded
    without its history: its version then has to do."""
    def git(*words):
        return subprocess.run(["git", "-C", ROOT, *words], capture_output=True, text=True).stdout.strip()

    # A copy can lie in somebody's own repository, whose commits say nothing of it.
    if not (top := git("rev-parse", "--show-toplevel")) or os.path.realpath(top) != os.path.realpath(ROOT):
        return {"commit": ""}
    return {"commit": git("rev-parse", "HEAD"), **({"changed": True} if git("status", "--porcelain", "--untracked-files=no") else {})}
