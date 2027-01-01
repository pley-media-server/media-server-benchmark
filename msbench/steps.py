"""What is done to a server, one step at a time, and what is measured of it.

Runs in the load generator's container: `python3 -m msbench.steps <job as JSON>`.
Each measurement is a line of JSON on stdout. msbench/measures.py says what
each of their names means."""

import json
import math
import os
import re
import statistics
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

from . import media, picture
from .http import address
from .meter import CGROUPS, Meter, find_cgroup
from .player import KINDS
from .servers import SERVERS

STEPS = {}


def step(function):
    STEPS[function.__name__] = function
    return function


def emit(measure, value=None, **detail):
    print(json.dumps({"measure": measure, "value": value, **({"detail": detail} if detail else {})}), flush=True)


def say(*words):
    print(*words, file=sys.stderr, flush=True)


def percentile(values, share):
    values = sorted(values)
    return values[max(0, math.ceil(len(values) * share) - 1)]


class Job:
    def __init__(self, said):
        self.host, self.container, self.options = said["host"], said["container"], said.get("options", {})
        self.step, self.kind = said["step"], SERVERS[said["kind"]]
        if said["step"] != "start":
            # By its address, so that no lookup is part of what is timed.
            self.server = self.kind(address(self.host, wait=2) or self.host)

    def meter(self, every=0.25):
        return Meter(find_cgroup(self.container), every)

    def rest(self, seconds=120):
        """Waits until the server is done with what came before, such as a stream that was stopped, or says that it
        isn't: what is measured next would have to share the processor with that."""
        meter = self.meter()
        if not until(lambda: meter.quiet(1.5), seconds, every=0.1):
            emit("restless", None, step=self.step, play=self.options.get("play"), cores=round(meter.cores(1.5), 2))
        meter.end()

    def others(self):
        """The processor time that everything in Docker has used, and how much of it neither the server nor the load
        generator."""
        with open(f"{CGROUPS}/cpu.stat") as file:
            everything = int(file.readline().split()[1]) / 1e6
        with open(f"{find_cgroup(self.container)}/cpu.stat") as file:
            return everything, everything - int(file.readline().split()[1]) / 1e6 - self.generator()[0]

    def generator(self):
        """The processor time that the load generator, which this runs in, has used so far, and when that was."""
        with open("/sys/fs/cgroup/cpu.stat") as file:
            return int(file.readline().split()[1]) / 1e6, time.perf_counter()

    def generator_full(self, before, threads, seconds=None):
        """Whether it was busy for nearly all of the time since `before` on as many cores as it can use."""
        cpu, at = self.generator()
        cores = (cpu - before[0]) / (seconds or at - before[1])
        return {"generator_full": True} if cores > 0.85 * min(threads, len(os.sched_getaffinity(0))) else {}


def add_libraries(server, libraries):
    """Has them scanned, and gives the time that began: when the first was added, or for a server that has to be asked
    to scan, when it was. Adding one isn't scanning it, and some take a second for it on purpose."""
    started = time.perf_counter()
    for name, kind, path in libraries:
        server.add_library(name, kind, path)
    if not server.scans_new_libraries:
        started = time.perf_counter()
        server.scan()
    return started


def until(condition, seconds, every=0.25):
    """Whether `condition` came true in time. A server too busy to answer isn't there yet."""
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        try:
            if condition():
                return True
        except (OSError, RuntimeError, ValueError, KeyError) as error:
            say("  waiting:", error)
        time.sleep(every)
    return False


def each_file(folders):
    for folder in folders:
        for path, _, names in os.walk(folder):
            yield from (os.path.join(path, name) for name in names)


@step
def files(job):
    """What the system keeps of the files in memory, made the same before every server: nothing of the library, as the
    first server would else be the only one to wait for the disk, and all of the films, as no test is of the disk."""
    for name in each_file(job.options["forget"]):
        file = os.open(name, os.O_RDONLY)
        os.posix_fadvise(file, 0, 0, os.POSIX_FADV_DONTNEED)
        os.close(file)
    for name in each_file(job.options["keep"]):
        with open(name, "rb", buffering=0) as file:
            while file.read(8 << 20):
                pass


# Starting


@step
def start(job):
    """Waits for a server that isn't started yet, and says when it first answered. With `play` also when it first
    played, as some answer before they are ready for that."""
    emit("waiting")
    end, server = time.time() + job.options["limit"], None
    while time.time() < end:
        try:
            if server is None and (found := address(job.host)):
                server = job.kind(found)
            if server and server.ready():
                emit("ready", time.time())
                break
        except OSError:
            pass
        time.sleep(0.005)
    else:
        raise RuntimeError("It never answered.")
    if job.options.get("play"):
        first_play(server, 60)


def first_play(server, seconds):
    item, problem, end = None, None, time.time() + seconds
    while time.time() < end:
        try:
            if item is None:
                server.login()
                item = server.find("Films", KINDS["remux"].film)
            played = server.play(item, "remux")
            try:
                if len(played.first_picture()) > 2000:
                    emit("played", time.time())
                    return
            finally:
                server.stop(played)
        except (OSError, RuntimeError, ValueError, KeyError) as error:
            problem = error
        time.sleep(0.05)
    emit("error", None, step="first_play", error=f"It never played: {problem}"[:600])


@step
def setup(job):
    job.server.setup(job.options.get("code"))
    emit("version", job.server.version())


# Libraries


def watch_scan(job, meter, started, before, want, libraries):
    """Follows a scan of `libraries` to its end, and to the end of what the server does after it."""
    server, limit = job.server, job.options["limit"]
    first = listed = ended = idle = None
    done = count = spent = unread = looked_at = 0
    curve, failures = [], 0
    while (elapsed := time.perf_counter() - started) < limit:
        asked = time.perf_counter()
        try:
            # Counting takes the server more work the larger its library is: no more once all are there.
            if listed is None:
                count = server.count() - before
            busy = server.busy()
            if not busy and count and (listed or not want or count >= want):
                # The same work for all: a scan is over once the files were read, and not only listed.
                unread, looked_at = map(sum, zip(*(server.unread(name, kind) for name, kind, _ in libraries)))
                ended = ended or time.perf_counter()
        except (OSError, RuntimeError, ValueError, KeyError) as error:
            failures += 1
            busy = True
            say("  asking failed:", error)
        elapsed, took = time.perf_counter() - started, time.perf_counter() - asked
        spent += took
        if not curve or count != curve[-1][1]:
            curve.append([round(elapsed, 2), count])
        if count and first is None:
            first = elapsed
        # Its end is between the last answer that it was busy and the first that it wasn't.
        if busy:
            done, idle = elapsed, None
        elif idle is None:
            idle = asked - started
        if want and count >= want and listed is None:
            listed = elapsed
        if not busy and (listed or not want) and count:
            if unread and time.perf_counter() - ended < job.options["background"]:
                done = idle = elapsed
                time.sleep(0.25)
                continue
            done = max((done + idle) / 2, listed or 0)
            listed = listed or done
            break
        # The questions may take the server a fortieth of one core's time, and no more.
        time.sleep(max(0.25, min(40 * took, 0.03 * elapsed)))
    else:
        emit("scan.cut_off", limit, count=count, want=want)
        return None
    rest = time.perf_counter() + job.options["background"]
    while not meter.quiet() and time.perf_counter() < rest:
        time.sleep(0.25)
    return {
        "first": first, "listed": listed, "done": done, "count": count, "curve": curve,
        "quiet": max(done, time.perf_counter() - started - 4), "unfinished": not meter.quiet(),
        "asking": round(spent, 2), "failures": failures, "unread": unread, "looked_at": looked_at,
    }


@step
def scan(job):
    """A first scan of a library the server has never seen."""
    options = job.options
    if options.get("folder"):
        media.remove_added(options["folder"])
    job.server.login()
    before = job.server.count()
    os.sync()
    meter = job.meter()
    started = add_libraries(job.server, options["libraries"])
    said = watch_scan(job, meter, started, before, options.get("want"), options["libraries"])
    # What is written waits in memory for up to half a minute before it counts as written.
    os.sync()
    used = meter.end()
    if said is None:
        raise RuntimeError("The scan was cut off.")
    emit("scan.first", said["first"])
    emit("scan.listed", said["listed"], curve=said["curve"], count=said["count"], want=options.get("want"))
    emit("scan.done", said["done"], **{name: said[name] for name in ("asking", "failures", "unread", "looked_at")})
    # Still at work when the time for that was over: then it takes at least as long as this.
    emit("scan.quiet", said["quiet"], **({"unfinished": True} if said["unfinished"] else {}))
    emit("scan.cpu", used.cpu)
    emit("use.cores.scan", used.cpu / said["quiet"])
    emit("scan.memory", used.memory)
    emit("scan.read", used.read)
    emit("scan.written", used.written)


@step
def rescan(job):
    """A scan of a library in which nothing changed.

    Such a scan can be over before anyone could ask whether it is, and asking costs more than it does. So its end is when
    the server last worked, as its processor time shows every 20 ms, and it is only asked once it has rested. Where it
    then says that it isn't done, as when it waits for a slow disk, the end is when it is."""
    server = job.server
    server.login()
    job.rest()
    meter, started = job.meter(every=0.02), time.perf_counter()
    server.scan()
    end, busy = started + job.options["limit"], started
    while time.perf_counter() < end:
        time.sleep(0.1)
        worked = max(busy, meter.worked())
        if time.perf_counter() - worked > 1.5:
            cpu = meter.cpu() - meter.history[0][1]
            if not server.busy():
                break
            busy = time.perf_counter()
            time.sleep(0.25)
    else:
        raise RuntimeError("The scan was cut off.")
    meter.end()
    emit("rescan.done", max(0.02, worked - started))
    emit("rescan.cpu", cpu)


@step
def add(job):
    """Movies added to a library that was scanned: how long until a scan has them."""
    options, server = job.options, job.server
    server.login()
    before = server.count()
    try:
        media.add_titles(options["folder"], options["titles"], "mkv-h264-aac")
        started = time.perf_counter()
        server.scan()
        # Some list a movie before they read it. The added ones are the first by title, which `unread` looks at.
        if not until(lambda: server.count() >= before + options["titles"] and not server.unread("Movies", "movies")[0],
                     options["limit"], every=0.05):
            raise RuntimeError("The added movies never came.")
        emit("add.read", time.perf_counter() - started, titles=options["titles"])
        # They get to finish before the movies are gone again.
        meter = job.meter()
        until(lambda: not server.busy() and meter.quiet(), options["background"])
        meter.end()
    finally:
        media.remove_added(options["folder"])


# Browsing


@step
def browse(job):
    """Pages and posters, one page at a time, as one person opens them."""
    options, server, parts = job.options, job.server, job.options["parts"]
    server.login()
    pages, posters = server.pages("Movies", "TV" if options["shows"] else None, options["search"])
    job.rest()
    browser = Browser(server)
    for name, several in pages.items() if "pages" in parts else ():
        if not several:
            say(f"  {name}: nothing of it is there")
            continue
        # A home page is opened again and again, and a movie's seldom: where there are several, each is opened once.
        skip = min(5, len(several) // 4) if len(several) > 1 else 5
        count = min(len(several), options["requests"] + skip) if len(several) > 1 else options["requests"] + skip
        times, sizes = zip(*(browser.open(several[number % len(several)]) for number in range(count)))
        kept = times[skip:]
        emit(f"browse.{name}", statistics.median(kept), p95=percentile(kept, 0.95), first=times[0],
             bytes=round(statistics.mean(sizes)), requests=len(several[0]), pages=len(kept))

    wanted = posters[:options["posters"]] if "posters" in parts else []
    for measure in ("posters.first", "posters.again") if wanted else ():
        started = time.perf_counter()
        answers = browser.load(wanted, {"Accept": PICTURES})
        took = time.perf_counter() - started
        missing = sum(answer.status != 200 or len(answer.body) < 500 for answer in answers)
        sizes = [len(answer.body) for answer in answers]
        if missing:
            raise RuntimeError(f"{missing} of {len(wanted)} posters are missing")
        emit(measure, took, posters=len(wanted), bytes=round(statistics.mean(sizes)))


@step
def browse_many(job):
    """The same pages, asked for by many at once."""
    job.server.login()
    pages, _ = job.server.pages("Movies", None, [])
    for name in ("grid", "detail"):
        job.rest()
        load(job, name, [paths[0] for paths in pages[name]])


PICTURES = "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
"""What Chrome says of the pictures it takes. Some servers send a WebP for it, which is smaller and takes longer to make."""


class Browser:
    """Loads pages as browsers do: compressed, and over as many as 6 connections, which it keeps."""

    def __init__(self, server):
        self.http, self.local = server.http, threading.local()
        self.pool = ThreadPoolExecutor(6)

    def one(self, path, headers):
        if not hasattr(self.local, "http"):
            self.local.http = self.http.another()
        return self.local.http.request("GET", path, headers=headers)

    def load(self, paths, headers):
        """All of them at once."""
        return list(self.pool.map(lambda path: self.one(path, headers), paths))

    def open(self, page):
        """The first of its paths says what the page has, and the others fill it: how long that took, and its bytes."""
        headers = {"Accept-Encoding": "gzip"}
        started = time.perf_counter()
        answers = [self.http.request("GET", page[0], headers=headers)]
        if page[1:]:
            answers += self.load(page[1:], headers)
        took = time.perf_counter() - started if page[1:] else answers[0].seconds
        for path, answer in zip(page, answers):
            if answer.status != 200 or not answer.body:
                raise RuntimeError(f"{path[:140]} answered {answer.status} with {len(answer.body)} bytes")
        return took, sum(len(answer.body) for answer in answers)


@step
def browse_busy(job):
    """The same pages for someone who browses while two others have a film transcoded."""
    options, server = job.options, job.server
    server.login()
    pages, _ = server.pages("Movies", None, [])
    job.rest()
    browser = Browser(server)
    item = films(server)["transcode"]
    watching, over, turn = threading.Barrier(3, timeout=90), threading.Event(), threading.Lock()

    def watch(_):
        # One after the other: how films start at once is no part of this.
        with turn:
            played = server.play(item, "transcode")
            try:
                played.first_picture()
            except BaseException:
                watching.abort()
                server.stop(played)
                raise
        try:
            watching.wait()
            for _ in played.stream(time.perf_counter() + 120):
                if over.is_set():
                    return True
            return False
        finally:
            server.stop(played)

    times = {"grid": [], "detail": []}
    # Movies that no other test has opened, from the end of the 100, as some servers remember those that were. The first
    # ten aren't counted: a server that was just started has to get going.
    skip = 10
    with ThreadPoolExecutor(2) as pool:
        watched = [pool.submit(watch, number) for number in range(2)]
        try:
            try:
                watching.wait()
            except threading.BrokenBarrierError:
                errors = [watcher.exception() for watcher in watched]
                raise next((error for error in errors if error and not isinstance(error, threading.BrokenBarrierError)),
                           RuntimeError("The films never began")) from None
            for number in range(skip + min(options["requests"], 35)):
                for name, seconds in times.items():
                    seconds.append(browser.open(pages[name][-1 - number % len(pages[name])])[0])
                    # As a person clicks, and so that all of it isn't over between two segments.
                    time.sleep(0.05)
        finally:
            over.set()
        if not all(watcher.result() for watcher in watched):
            raise RuntimeError("The films were over before the pages were.")
    for name, seconds in times.items():
        emit(f"busy.{name}", statistics.median(seconds[skip:]), p95=percentile(seconds[skip:], 0.95))


def wrk(http, path, threads, connections, seconds, *more, last=()):
    """Asks for `path` over and over: how many answers came a second and in all, and how many were none."""
    headers = [word for key, value in http.headers.items() for word in ("-H", f"{key}: {value}")]
    url = path if path.startswith("http") else f"http://{http.host}:{http.port}{path}"
    said = subprocess.run(
        ["wrk", f"-t{threads}", f"-c{connections}", f"-d{seconds}s", "--timeout", "30s", "--latency", *headers, *more, url,
         *(["--", *last] if last else [])], capture_output=True, text=True, check=True).stdout
    slow = re.search(r"99%\s+([\d.]+)(us|ms|s|m)\b", said)
    errors = re.search(r"Non-2xx or 3xx responses: (\d+)", said)
    lost = re.search(r"Socket errors: connect (\d+), read (\d+), write (\d+), timeout (\d+)", said)
    refused, broken = int(errors[1]) if errors else 0, sum(map(int, lost.groups())) if lost else 0
    return {
        "rate": float(re.search(r"Requests/sec:\s+([\d.]+)", said)[1]), "total": int(re.search(r"(\d+) requests in", said)[1]),
        "p99": float(slow[1]) * {"us": 1e-6, "ms": 1e-3, "s": 1, "m": 60}[slow[2]],
        "refused": refused, "broken": broken, "failed": refused + broken,
    }


TURNS = """
-- Each thread goes round through the paths, from a place of its own.
local threads = 0
function setup(thread)
  thread:set("number", threads)
  threads = threads + 1
end
function init(said)
  paths, at = said, math.floor(#said / 4 * number)
end
function request()
  at = at % #paths + 1
  return wrk.format(nil, paths[at])
end
"""


def load(job, name, paths):
    """Many at once, each asking for the next of `paths`."""
    options, http, path = job.options, job.server.http, paths[0]
    with open("/tmp/turns.lua", "w") as file:
        file.write(TURNS)
    meter, before = job.meter(), job.generator()
    answers = wrk(http, path, 4, options["connections"], options["seconds"], "-H", "Accept-Encoding: gzip",
                  "-s", "/tmp/turns.lua", last=[path.replace(" ", "%20") for path in paths])
    full = job.generator_full(before, 4)
    used = meter.end()
    if answers["failed"] > answers["total"] * 0.01:
        now = http.request("GET", path).status
        raise RuntimeError(f"Under load, {answers['refused']} requests for {name} were answered with an error and "
                           f"{answers['broken']} with nothing. One alone is now answered with {now}")
    emit(f"load.{name}", answers["rate"], failed=answers["failed"], p99=answers["p99"], **full)
    emit(f"load.cpu.{name}", used.cpu / answers["total"] * 1000)
    emit(f"use.cores.{name}", used.cores)
    emit(f"use.memory.{name}", used.memory)


@step
def idle(job):
    """What it uses while nobody asks anything of it. Some give back what a scan or many requests took only minutes later:
    it is looked at once its memory hasn't fallen for a while."""
    meter = job.meter()
    lowest, since, end = meter.memory(), time.perf_counter(), time.perf_counter() + 300
    while time.perf_counter() < min(end, since + job.options["settle"]):
        time.sleep(0.5)
        if (now := meter.memory()) < lowest * 0.98:
            lowest, since = now, time.perf_counter()
    meter.end()
    meter = job.meter()
    time.sleep(job.options["seconds"])
    used = meter.end()
    emit("idle.cpu", used.cores)
    emit("idle.memory", meter.memory())


# Playing


def films(server):
    return {kind: server.find("Films", said.film) for kind, said in KINDS.items()}


@step
def warm_up(job):
    """A few videos before anything is timed, so that what a server does only once in its life isn't counted, such as to
    download a codec: a library of one video of each kind, and the films, each of which is played for a moment."""
    server, folders = job.server, job.options["folders"]
    server.login()
    server.allow_load()
    add_libraries(server, [(name, "movies", path) for name, path in folders.items()])
    if not until(lambda: server.count() >= job.options["count"] and not server.busy(), job.options["limit"], every=0.5):
        raise RuntimeError(f"Only {server.count()} of {job.options['count']} videos came.")
    if "Films" in folders:
        found = films(server)
        if not all(found.values()):
            raise RuntimeError(f"It doesn't have the films by their names: {found}")
        for kind, item in found.items():
            try:
                with playing(server, item, kind):
                    pass
            except (OSError, RuntimeError, ValueError, KeyError) as error:
                # The test that is for it says so.
                say(f"  {kind} didn't play: {error}")
    meter = job.meter()
    until(meter.quiet, job.options["background"])
    meter.end()


@contextmanager
def playing(server, item, kind, start=0.0, length=1.0):
    """Presses Play, and gives the playback once its first picture can be shown, and how long that took. `start`: the
    second it was left at, of a film of `length`. It is stopped afterwards, whatever happens."""
    playback = server.play(item, kind, start)
    try:
        loaded = playback.first_picture(start / length if start else 0, start)
        took = playback.elapsed
        if len(loaded) < 2000:
            raise RuntimeError(f"{kind}: only {len(loaded)} bytes came")
        yield playback, took
    finally:
        server.stop(playback)


@step
def playback(job):
    """How long a person waits: for the first picture, for 10 seconds of film, after a jump, and to resume."""
    server, kind, runs = job.server, job.options["play"], job.options["runs"]
    server.login()
    item, length = films(server)[kind], job.options["length"]
    method = KINDS[kind].method
    job.rest()
    # One that isn't counted, for what is only read or started once.
    with playing(server, item, kind) as (warm, first):
        if bool(warm.direct) != (method == "direct"):
            raise RuntimeError(f"It answered {kind} with {warm.said}, which isn't the same work")
    emit(f"start.{kind}.said", None, **warm.said, first=round(first, 4))
    for run in range(runs):
        time.sleep(0.4)
        with playing(server, item, kind) as (played, took):
            emit(f"start.{kind}", took)
            if not played.direct:
                played.buffer(10)
                emit(f"buffer.{kind}", played.elapsed)
                # Far enough ahead that no server has it: some would wait for the stream to get there.
                target = length * (0.5 + 0.45 * ((run * 0.618) % 1))
                pressed = time.perf_counter()
                if played.segment_at(target) is None and not server.jump(played, target):
                    raise RuntimeError(f"Its stream ends before second {target:.0f}, and it has no way to jump there")
                played.fetch_at(target)
                emit(f"seek.{kind}", time.perf_counter() - pressed)
    for run in range(runs):
        time.sleep(0.4)
        with playing(server, item, kind, length * (0.2 + 0.7 * ((run * 0.618) % 1)), length) as (played, took):
            emit(f"resume.{kind}", took)


RANGES = """
-- Each thread is a viewer with a connection of its own, who reads the film on from a place of their own, a piece at a
-- time as players do. Once the time is over each gets the rest of their last piece: a download that is cut off can keep
-- a server busy for minutes, which would be measured as part of what comes next.
local piece, viewers, ffi = 8388608, {}, require("ffi")
ffi.cdef("typedef struct { long seconds, parts; } clock_time; int clock_gettime(int which, clock_time *now);")
local function now()
  local said = ffi.new("clock_time")
  ffi.C.clock_gettime(1, said)
  return tonumber(said.seconds) + tonumber(said.parts) / 1e9
end
function setup(thread)
  thread:set("number", #viewers)
  table.insert(viewers, thread)
end
function init(said)
  size, seconds = tonumber(said[1]), tonumber(said[2])
  at = math.floor(size / 9 * number / piece) * piece
  began, pieces, wrong, ended = now(), 0, 0, 0
end
function request()
  if at + piece > size then at = 0 end
  wrk.headers["Range"] = "bytes=" .. at .. "-" .. (at + piece - 1)
  at = at + piece
  return wrk.format()
end
function response(status)
  pieces, ended = pieces + 1, now()
  if status ~= 206 then wrong = wrong + 1 end
  if ended - began > seconds then wrk.thread:stop() end
end
function done()
  local all, wrong, rate = 0, 0, 0
  for _, viewer in ipairs(viewers) do
    all, wrong = all + viewer:get("pieces"), wrong + viewer:get("wrong")
    if viewer:get("pieces") > 0 then rate = rate + viewer:get("pieces") / (viewer:get("ended") - viewer:get("began")) end
  end
  print(string.format("PIECES %d WRONG %d RATE %.3f", all, wrong, rate))
end
"""
PIECE = 8 << 20


@step
def direct_stream(job):
    """The film as it is, read by several viewers at once as fast as the server gives it."""
    server, viewers, seconds = job.server, job.options["viewers"], job.options["seconds"]
    server.login()
    played = server.play(films(server)["direct"], "direct")
    http = played.http
    size = int(http.request("HEAD", played.direct).headers.get("Content-Length") or 0) or 200_000_000
    first = http.request("GET", played.direct, headers={"Range": f"bytes=0-{PIECE - 1}"})
    if first.status != 206 or len(first.body) != PIECE:
        raise RuntimeError(f"a range of the film answered {first.status} with {len(first.body)} bytes")
    with open("/tmp/ranges.lua", "w") as file:
        file.write(RANGES)
    job.rest()
    meter, before = job.meter(), job.generator()
    headers = [word for key, value in http.headers.items() for word in ("-H", f"{key}: {value}")]
    url = played.direct if played.direct.startswith("http") else f"http://{http.host}:{http.port}{played.direct}"
    said = subprocess.run(
        ["wrk", f"-t{viewers}", f"-c{viewers}", f"-d{seconds + 2}s", "--timeout", "30s", *headers, "-s", "/tmp/ranges.lua",
         url, "--", str(size), str(seconds)], capture_output=True, text=True, check=True).stdout
    pieces, wrong, rate = map(float, re.search(r"PIECES (\d+) WRONG (\d+) RATE ([\d.]+)", said).groups())
    full = job.generator_full(before, viewers, seconds)
    during, ended = meter.cpu() - meter.history[0][1], time.perf_counter()
    server.stop(played)
    # Some go on working for a while after that, in which they do as much again as in the sending.
    if not until(lambda: meter.quiet(1.5), 150, every=0.1):
        emit("restless", None, step="direct_stream", play="direct", cores=round(meter.cores(1.5), 2))
    after = time.perf_counter() - ended - 1.5
    used = meter.end()
    if wrong or not rate:
        raise RuntimeError(f"{wrong:.0f} of {pieces:.0f} pieces of the film failed")
    emit("direct.rate", rate * PIECE, viewers=viewers, **full)
    emit("direct.cpu", used.cpu / (pieces * PIECE / 1e9), sending=during / (pieces * PIECE / 1e9), after=round(max(0, after), 1))
    emit("use.cores.direct", during / seconds)
    emit("use.memory.direct", used.memory)


@step
def streams(job):
    """Several people watch at once, each loading their film for some seconds as fast as it is made: how many times faster
    than it is watched, and what a minute of it costs. Both are counted from the first segment to the last one, as the
    wait for the first is measured by itself. With `judge`, what the first of them got is then looked at."""
    server, kind = job.server, job.options["play"]
    count, seconds, judged = job.options["streams"], job.options["seconds"], job.options.get("judge")
    quality = bool(judged and job.options["quality"])
    needed = (picture.SECONDS if quality else 10) + 4 if judged else 0
    server.login()
    item = films(server)[kind]
    # Once before, so that it is the same whether or not other tests played this film already.
    with playing(server, item, kind):
        pass
    job.rest()
    meter, before = job.meter(), job.generator()

    def watch(number):
        """[(when a segment was there, the processor time until then, its seconds)], its bytes, and the first of them."""
        played, came, size, kept, held = server.play(item, kind), [], 0, [], 0.0
        try:
            played.load_playlist()
            played.wait_for_segment(0)
            for length, data in played.stream(time.perf_counter() + 600):
                over = len(came) > 1 and came[-1][0] - came[0][0] >= seconds
                if not over:
                    size += len(data)
                    if length:
                        came.append((time.perf_counter(), meter.cpu(), length))
                if number == 0 and held < needed:
                    kept.append(data)
                    held += length
                elif over:
                    break
            return came, size, kept, held
        finally:
            server.stop(played)

    with ThreadPoolExecutor(count) as pool:
        watched = list(pool.map(watch, range(count)))
    used = meter.end()
    every = [came for came, *_ in watched]
    if not all(len(came) > 1 for came in every):
        raise RuntimeError("A stream ended after its first segment")
    speeds = [sum(length for *_, length in came[1:]) / (came[-1][0] - came[0][0]) for came in every]
    # The processor's time for what came while all of them were watching.
    began, ended = max((came[0] for came in every)), min((came[-1] for came in every))
    film = sum(length for came in every for at, _, length in came if began[0] < at <= ended[0])
    if not film:
        began, ended = min((came[0] for came in every)), max((came[-1] for came in every))
        film = sum(length for came in every for *_, length in came[1:])
    whole = sum(length for came in every for *_, length in came)
    # The one who gets the least: below 1 their film stops, however fast the others' are.
    emit(f"speed.{kind}.{count}", min(speeds), all=sum(speeds), film=round(whole),
         kbps=round(sum(size for _, size, *_ in watched) * 8 / whole / 1000), **job.generator_full(before, 1))
    emit(f"cost.{kind}.{count}", (ended[1] - began[1]) / (film / 60))
    emit(f"cores.{kind}.{count}", (ended[1] - began[1]) / (ended[0] - began[0]))
    emit(f"memory.{kind}.{count}", used.memory)
    if judged:
        _, _, kept, held = watched[0]
        judge(job.server, kind, kept, held, job.options["film"] if quality else None)


@step
def served(job):
    """What the server really sent, where no test of its speed has looked at that."""
    server, kind = job.server, job.options["play"]
    server.login()
    kept, held = [], 0.0
    with playing(server, films(server)[kind], kind) as (played, _):
        if played.direct:
            kept.append(played.read_range(0, 32 << 20))
        else:
            for length, data in played.stream(time.perf_counter() + 60):
                kept.append(data)
                held += length
                if held >= 14:
                    break
    judge(job.server, kind, kept, held)


def judge(server, kind, kept, seconds, film=None):
    """What a stream is: its codecs, size and bitrate, a frame of it, and how close it is to the `film` it was made from."""
    path = f"/tmp/served-{kind}.bin"
    try:
        with open(path, "wb") as file:
            file.writelines(kept)
        said = picture.describe(path)
        if seconds:
            said["kbps"] = round(os.path.getsize(path) * 8 / seconds / 1000)
        emit(f"served.{kind}", None, **said, problems=picture.problems(kind, said, server.no_hdr), **(
            {"frame": picture.frame(path)} if kind == "hdr" else {}))
        if film:
            try:
                mean, low = picture.vmaf(path, film)
            except (OSError, subprocess.SubprocessError, ValueError, KeyError, ZeroDivisionError) as error:
                # Of the benchmark's own, and not the server's.
                emit("error", None, step="vmaf", play=kind, tool=True, error=f"{type(error).__name__}: {error}"[:600])
                return
            emit("quality.transcode", mean, kbps=said.get("kbps"))
            emit("quality.low", low)
    finally:
        if os.path.exists(path):
            os.remove(path)


if __name__ == "__main__":
    said = json.loads(sys.argv[1])
    try:
        job = Job(said)
        before = None if said["step"] == "start" else (*job.others(), time.perf_counter())
        STEPS[said["step"]](job)
        if before:
            everything, others = job.others()
            took = time.perf_counter() - before[2]
            emit("others", round((others - before[1]) / took, 2), docker=round((everything - before[0]) / took, 2))
    except Exception as error:
        say(f"  {type(error).__name__}: {error}")
        emit("error", None, step=said["step"], play=said.get("options", {}).get("play"),
             error=f"{type(error).__name__}: {error}"[:600])
        sys.exit(1)
