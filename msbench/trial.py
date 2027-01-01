"""./bench try: every method of a server's class, asked once on a tiny library, and what is wrong with its answers.

Nothing is measured. It is for whoever writes the class, and takes minutes where a run takes half an hour. The first half
is the command; the other runs in the load generator's container, as `python3 -m msbench.trial <job as JSON>`."""

import json
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import picture
from .docker import docker, exec_json
from .media import SEARCHES, warm_up_folder
from .player import KINDS
from .run import LOAD, PACE, Run
from .steps import PICTURES, Browser, Job, add_libraries, emit, playing, until

SETTINGS = {
    "rounds": 1, "limits": {"start": "90s"}, "films": {"source": "generated", "minutes": 4}, "browsing": {"posters": 20},
    "library": {"videos": 100, "movies": 0.6, "seasons": 2, "episodes": 10, "added": 20, "movies_folder": "", "shows_folder": ""},
}
MARKS = {True: "ok  ", False: "NO  ", None: "look"}


class Trial(Run):
    """One server, started from nothing, with a word on each thing that it is asked."""

    right = wrong = 0

    def go(self):
        """Whether all was right."""
        self.prepare()
        self.entry, self.round = self.entries[0], 1
        self.say(f"\n{self.entry.name}")
        try:
            self.trial()
        finally:
            self.keep_log()
            self.remove()
            docker("rm", "-f", LOAD, PACE, check=False)
            self.computer.end()
        return not self.wrong

    def told(self, good, what, says=""):
        self.right, self.wrong = self.right + (good is True), self.wrong + (good is False)
        self.say(f"  {MARKS[good]} {what}{f': {says}' if says else ''}")
        return good is not False

    def write(self, measure, value, detail=None):
        """A run's own steps say here what went wrong."""
        if measure == "error":
            self.told(False, detail.get("step", "start"), detail["error"])

    def ask(self, part, timeout, **options):
        """Has a part of the checks done. Whether those after it can be."""
        arguments = ["python3", "-m", "msbench.trial", self.job(part, options)]
        good = True
        for said in exec_json(LOAD, arguments, timeout, self.log):
            detail = said["detail"]
            if said["measure"] == "check":
                self.told(said["value"], detail["what"], detail["says"])
            else:
                good = self.told(False, part, detail["error"])
            good = good and not detail.get("needed")
        return good

    def trial(self):
        self.create()
        if not self.start(None):
            self.ended_early()
            return
        self.told(True, "ready()", f"it answers on port {self.entry.type.port}")
        code = self.setup_code()
        if self.entry.type.setup_code and not code:
            self.told(False, "setup_code", "nothing in its log matches that pattern")
        if not self.ask("first", 180, code=code):
            return
        docker("stop", "-t", 30, self.entry.container)
        if not self.start(None):
            self.ended_early()
            return
        self.told(True, "it starts again, set up")
        libraries = [[("Films", "movies", self.films), ("Warm-up", "movies", warm_up_folder())],
                     [("Movies", "movies", f"{self.library}/Movies"), ("TV", "shows", f"{self.library}/TV")]]
        if self.ask("library", 900, libraries=libraries):
            self.ask("browsing", 300, movies=f"{self.library}/Movies", shows=f"{self.library}/TV")
            self.ask("playing", 900, length=self.config["films"]["minutes"] * 60)

    def ended_early(self):
        """The end of its log, which mostly says why."""
        state, code = docker("inspect", self.entry.container, "--format", "{{.State.Status}} {{.State.ExitCode}}").split()
        self.say(f"       Its container is {state}{f' and ended with {code}' if state == 'exited' else ''}. The end of its log:")
        said = subprocess.run(["docker", "logs", "--tail", "12", self.entry.container], capture_output=True, text=True)
        for line in (said.stdout + said.stderr).splitlines()[-12:]:
            self.say(f"       | {line[:200]}")

    def environment(self, said):
        """Nothing is measured, so nobody has to know where."""


# In the container


class Checks:
    def __init__(self, job):
        self.job, self.server = job, job.server

    def __call__(self, what, does, needed=False):
        """Says whether `does` went well, and the words that it gave. `needed`: what comes after can't be asked without
        it."""
        try:
            said = does()
            # One of the server's methods can give anything, such as a token, which is nobody's business.
            emit("check", True, what=what, says=said if isinstance(said, str) else "")
            return True
        except Look as said:
            emit("check", None, what=what, says=str(said))
            return True
        except NotImplementedError:
            says = "it isn't written yet"
        except Exception as error:
            says = f"{'' if type(error) in (Wrong, RuntimeError) else type(error).__name__ + ': '}{error}{where(error)}"
        emit("check", False, what=what, says=says[:700], needed=needed)
        return False


class Wrong(Exception):
    """An answer that isn't what it should be."""


class Look(Exception):
    """One that can be right, and that somebody should look at."""


def need(condition, says):
    if not condition:
        raise Wrong(says)


def where(error):
    """The line of the server's class that it came from."""
    lines = [f"{os.path.basename(frame.filename)}:{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
             if "/adapters/" in frame.filename or "/servers/" in frame.filename]
    return f" ({lines[-1]})" if lines else ""


def first(check):
    """Its first start."""
    server = check.server

    def version():
        said = server.version()
        need(said and isinstance(said, str), f"it gave {said!r}, and should give its version in words")
        return said

    check("setup()", lambda: server.setup(check.job.options["code"]), needed=True)
    check("version()", version)


def library(check):
    server, (early, later) = check.server, check.job.options["libraries"]
    if not check("login()", server.login, needed=True):
        return
    check("allow_load()", server.allow_load)

    def empty():
        need((count := server.count()) == 0, f"it gave {count!r} for a server without a library")
        return "0 without a library"

    def rests():
        # Some have work of their own just after a start, which they don't tell from a scan.
        until(lambda: server.busy() is False, 90)
        need((busy := server.busy()) is False, f"it gives {busy!r} for a server without a library, and should give False")

    if not (check("count()", empty, needed=True) and check("busy()", rests, needed=True)):
        return
    for libraries in (early, later):
        names = " and ".join(name for name, *_ in libraries)
        if not check(f"scanning {names}", lambda: scanned(check.job, libraries), needed=True):
            return
    for name, kind in (("Movies", "movies"), ("TV", "shows")):
        check(f"unread({name!r})", lambda: all_read(server, name, kind))
    check("scan() with nothing new", lambda: again(check.job))


def scanned(job, libraries, limit=240):
    server = job.server
    want = sum(name.rsplit(".", 1)[-1] in ("mkv", "mp4", "ts", "avi")
               for _, _, folder in libraries for _, _, names in os.walk(folder) for name in names)
    before, began, seen = server.count(), time.perf_counter(), False
    add_libraries(server, libraries)
    while True:
        busy, count = server.busy(), server.count() - before
        seen = seen or busy
        if count >= want and not busy:
            break
        need(time.perf_counter() - began < limit, f"after {limit} seconds count() says {count} of {want} videos, and busy() {busy}")
        time.sleep(0.05)
    took = time.perf_counter() - began
    time.sleep(3)
    need(not server.busy(), "busy() said that the scan was over, and seconds later that it wasn't")
    need((count := server.count() - before) == want, f"count() says {count}, and there are {want} videos")
    if not seen:
        raise Look(f"{want} videos in {took:.1f} s, but busy() never said that a scan was going. Does it know?")
    return f"{want} videos in {took:.1f} s"


def all_read(server, name, kind):
    """Some read the files after they have listed them."""
    until(lambda: not server.unread(name, kind)[0], 60)
    said = server.unread(name, kind)
    need(isinstance(said, tuple) and len(said) == 2, f"it gave {said!r}, and should give how many are unread, of how many")
    unread, looked_at = said
    need(0 < looked_at <= 100, f"it looked at {looked_at} of them, and should look at the first 100 or as many as there are")
    need(not unread, f"{unread} of {looked_at} still seem unread a minute after the scan")
    return f"all {looked_at} are read"


def again(job):
    server, before = job.server, job.server.count()
    server.scan()
    time.sleep(1)
    need(until(lambda: not server.busy(), 120), "busy() still says that it scans after two minutes")
    need((count := server.count()) == before, f"count() went from {before} to {count}")


PAGES = ("home", "grid", "grid_deep", "detail", "episodes", "search")


def browsing(check):
    server = check.server
    titles, shows = (sorted(name.rsplit(" (", 1)[0] for name in os.listdir(check.job.options[kind])) for kind in ("movies", "shows"))
    # Whole words: some servers look only for those, or for how words begin.
    words = [word for word in SEARCHES if any(word in title.lower().split() for title in titles)][:5]
    found = []
    check("login(), a second time", server.login)

    def made():
        pages, posters = server.pages("Movies", "TV", words)
        need(set(pages) == set(PAGES), f"it should have the pages {', '.join(PAGES)}, and has {', '.join(pages)}")
        need(all(type(path) is str for several in pages.values() for page in several for path in page), "a path isn't text")
        need(server.pages("Movies", None, []), "")
        found.extend((pages, posters))

    if not check("pages()", made):
        return
    (pages, posters), browser = found, Browser(server)

    def asked(paths):
        return " ".join(server.http.request("GET", path).body.decode(errors="replace") for path in paths)

    def page(name):
        several = pages[name]
        need(several, "there are none")
        seconds, size = browser.open(several[0])
        text = asked(several[0])
        holds = [title for title in titles if title in text]
        says = (f"{f'{size / 1000:,.0f} kB' if size >= 1000 else f'{size} bytes'} in {seconds * 1000:.0f} ms"
                f"{f', {len(several[0])} requests' if len(several[0]) > 1 else ''}")
        if name == "home":
            need(holds or any(show in text for show in shows), "none of the library's titles is on it")
        if name in ("grid", "grid_deep"):
            want = titles if name == "grid" else titles[int(len(titles) * 0.8):]
            need(set(want) <= set(holds), f"{len(set(want) & set(holds))} of the {len(want)} movies that should be on it are there")
            if name == "grid_deep":
                need(len(holds) < len(titles), "it has every movie, and should begin at 80% of the library")
            if sorted(holds, key=text.index) != holds:
                raise Look(f"{says}, all {len(want)} movies, but maybe not by title: look at the order")
            return f"{says}, {len(want)} movies by title"
        if name == "detail":
            need(len({paths[0] for paths in several}) == len(titles), f"it has {len(several)} pages for the first {len(titles)} movies")
            need(len(holds) > 0, "it doesn't have the movie's title")
        if name == "episodes":
            need(len(several) == 4, f"it has {len(several)} pages, and there are 4 seasons")
            for paths in several:
                need((most := longest(asked(paths))) in (None, 10), f"{paths[0]} has a list of {most}, and the season has 10 episodes")
        if name == "search":
            need(len(several) == len(words), f"it has {len(several)} pages for {len(words)} words")
            for word, paths in zip(words, several):
                text = asked(paths)
                need(any(word in title.lower().split() and title in text for title in titles), f"no movie with {word!r} was found")
        return f"{says}, {len(several)} of them" if len(several) > 1 else says

    for name in PAGES:
        check(f"pages(): {name}", lambda: page(name))

    def pictures():
        need(len(posters) >= 20, f"it has {len(posters)} for {len(titles)} movies, each of which has one")
        answers = browser.load(posters, {"Accept": PICTURES})
        bad = [(path, answer) for path, answer in zip(posters, answers) if answer.status != 200 or not is_picture(answer.body)]
        need(not bad, f"{len(bad)} of {len(posters)} aren't a picture. {bad and bad[0][0][:120]} answered {bad and bad[0][1].status}")
        with open("/tmp/trial.bin", "wb") as file:
            file.write(answers[0].body)
        wide = picture.describe("/tmp/trial.bin")["width"]
        os.remove("/tmp/trial.bin")
        says = f"{len(posters)}, {sum(len(answer.body) for answer in answers) / len(answers) / 1000:,.0f} kB each, {wide} pixels wide"
        if not 250 <= wide <= 400:
            raise Look(f"{says}. They should be 300, or the next size that it makes")
        return says

    check("pages(): posters", pictures)


def longest(text):
    """How many things the longest list in an answer has, or `None` if it isn't JSON."""
    def lists(said):
        if isinstance(said, list):
            yield len(said) if said and isinstance(said[0], dict) else 0
        for part in said.values() if isinstance(said, dict) else said if isinstance(said, list) else ():
            yield from lists(part)
    try:
        return max(lists(json.loads(text)), default=0)
    except ValueError:
        return None


def is_picture(data):
    return data[:3] == b"\xff\xd8\xff" or data[:4] in (b"\x89PNG", b"GIF8") or data[8:12] == b"WEBP" or data[4:12] == b"ftypavif"


def playing_back(check):
    server, length, job = check.server, check.job.options["length"], check.job
    server.login()
    items = {}

    def find():
        for kind, said in KINDS.items():
            items[kind] = server.find("Films", said.film)
            need(items[kind], f"it doesn't find {said.film!r} in Films")
        need(server.find("Films", "No Such Film") is None, "it finds a film that isn't there, and should give None")

    if not check("find()", find):
        return

    def plays(kind):
        wanted = KINDS[kind]
        with playing(server, items[kind], kind) as (played, took):
            need(bool(played.direct) == (wanted.method == "direct"),
                 f"it sets `{'direct' if played.direct else 'url'}`, and for this should set `{'url' if played.direct else 'direct'}`")
            kept, held = [played.read_range(0, 32 << 20)] if played.direct else [], 0.0
            for seconds, data in () if played.direct else played.stream(time.perf_counter() + 90):
                kept.append(data)
                held += seconds
                if held >= 14:
                    break
        with open("/tmp/trial.bin", "wb") as file:
            file.writelines(kept)
        said = picture.describe("/tmp/trial.bin")
        if held:
            said["kbps"] = round(sum(map(len, kept)) * 8 / held / 1000)
        os.remove("/tmp/trial.bin")
        rate = f", {said['kbps']:,} kbit/s" if held else ""
        says = (f"first picture after {took:.2f} s. {said['width']}x{said['height']} {said['video']}, {said['audio']} with "
                f"{said['channels']} channels{rate}")
        if problems := picture.problems(kind, said, server.no_hdr):
            raise (Look if problems == [server.no_hdr] else Wrong)(f"{'; '.join(problems)}. {says}")
        return says

    def ends():
        need(until(lambda: meter.quiet(1.5), 20, every=0.1),
             f"{meter.cores(1.5):.1f} cores are still at work 20 seconds later. Is an FFmpeg left?")

    def resumes(kind):
        with playing(server, items[kind], kind, length / 2, length) as (_, took):
            return f"first picture after {took:.2f} s"

    def jumps():
        with playing(server, items["transcode"], "transcode") as (played, _):
            target, pressed = length * 0.8, time.perf_counter()
            if played.segment_at(target) is None:
                need(server.jump(played, target), "its playlist doesn't reach that far, so it needs a jump()")
            played.fetch_at(target)
            return f"there after {time.perf_counter() - pressed:.2f} s"

    def several():
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda _: one(), range(4)))

    def one():
        with playing(server, items["transcode"], "transcode"):
            time.sleep(1)

    for kind, said in KINDS.items():
        if check(f"play({kind!r})", lambda: plays(kind)):
            meter = job.meter()
            check(f"stop() after {kind}", ends)
            meter.end()
    check("play() from the middle, as it is", lambda: resumes("direct"))
    check("play() from the middle, transcoded", lambda: resumes("transcode"))
    check("a jump ahead", jumps)
    check("four films transcoded at once", several)
    if not server.notes:
        emit("check", None, what="notes", says="there are none. What did setup() change, and what does it do that others don't?")


if __name__ == "__main__":
    said = json.loads(sys.argv[1])
    {"first": first, "library": library, "browsing": browsing, "playing": playing_back}[said["step"]](Checks(Job(said)))
