"""python3 -m unittest: what can be tested without Docker."""

import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import tempfile
import tomllib
import unittest
import unittest.mock

from msbench import cli, config, media, picture, results, run, tests, trial
from msbench.http import first_address
from msbench.meter import Meter, find_cgroup
from msbench.player import parse_m3u8
from msbench.servers import BUILT_IN as SERVERS
from msbench.servers import load_own
from msbench.servers.base import Server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Settings(unittest.TestCase):
    def test_the_example_has_every_setting_with_its_default(self):
        with open(f"{ROOT}/benchmark.example.toml", "rb") as file:
            said = tomllib.load(file)
        self.assertEqual(said, {name: value for name, value in config.DEFAULTS.items() if name != "server"})

    def test_profiles_are_sound(self):
        for profile in config.PROFILES:
            config.load(profile=profile)

    def test_the_command_line_wins_over_the_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml") as file:
            file.write('rounds = 5\n[library]\nvideos = 800\n[server.next]\ntype = "pley"\nimage = "pley:dev"\n')
            file.flush()
            said = config.load(file.name, changes=["library.videos=900", {"servers": ["pley", "next"]}])
        self.assertEqual((said["rounds"], said["library"]["videos"], said["servers"]), (5, 900, ["pley", "next"]))
        self.assertEqual(config.DEFAULTS["library"]["videos"], 2000)

    def test_memory_is_read_as_docker_reads_it(self):
        self.assertEqual([config.in_bytes(said) for said in ("512m", "4g")], [512 * 1024 ** 2, 4 * 1024 ** 3])

    def test_mistakes_are_said(self):
        for change, says in (
            ("library.vidoes=3", "library.vidoes"), ("rounds=two", "rounds"), ("rounds=0", "rounds"),
            ("servers=['kodi']", "kodi"), ("servers=['plex', 'plex']", "twice"), ("tests=['speed']", "speed"),
            ("limits.scan='soon'", "soon"), ("limits.memory='lots'", "memory"), ("library.videos=50", "movies"),
            ("library.movies_folder='/nowhere/at/all'", "/nowhere"), ("films.source='youtube'", "films.source"),
            ("tests=['transcoding.direct']", "transcoding.direct"), ("tests=[]", "No tests"),
            ("servers=[]", "No servers"), ("library.mix.avi=1", "avi"), ("server.x.ports=[1]", "ports"),
            ("server.Plex.image='a'", "Plex"), ("rounds", "setting=value"), ("streaming.streams=[]", "streaming.streams"),
            ("transcoding.streams=['a']", "transcoding.streams"), ("browsing.requests=0", "browsing.requests"),
            ("library.seasons=0", "library.seasons"), ("browsing.connections=2", "connections"), ("playback.runs=0", "playback.runs"),
        ):
            with self.subTest(change), self.assertRaisesRegex(config.ConfigError, re.escape(says)):
                config.load(changes=[change])

    def test_times(self):
        self.assertEqual([config.seconds(said) for said in ("90s", "5m", "1.5h", "30")], [90, 300, 5400, 30])


STEPS = {
    "startup.new": {"startup.fresh", "startup.again"}, "startup.library": {"scan", "startup.library and plays"},
    "library.scan": {"scan", "disk"}, "library.rescan": {"scan", "rescan"}, "library.new": {"scan", "add"},
    "browsing.pages": {"scan", "browse pages"}, "browsing.posters": {"scan", "browse posters"},
    "browsing.many": {"scan", "browse_many"}, "browsing.busy": {"scan", "browse_busy"},
    **{f"playback.{kind}": {f"playback {kind}", f"served {kind}"} for kind in ("direct", "remux", "transcode", "hdr")},
    "streaming.direct": {"direct_stream", "served direct"}, "streaming.remux": {"streams remux"},
    "transcoding.transcode": {"streams transcode", "quality transcode"}, "transcoding.hdr": {"streams hdr"}, "idle": {"scan", "idle"},
}


class Choosing(unittest.TestCase):
    """Any servers with any tests."""

    def steps(self, *tests, servers=("plex",), fails=(), changes=()):
        """{server: what would be done to it}, without Docker."""
        said = config.load(changes=[{"tests": list(tests), "servers": list(servers), "rounds": 1}, *changes])
        done = {server: [] for server in servers}

        class Dry(run.Run):
            def __init__(self):
                self.config, self.own, self.library, self.films, self.folder = said, False, "/media/library", "/media/films", "/none"
                self.limits = {name: config.seconds(said["limits"][name]) for name in ("scan", "background", "start")}

            def step(self, name, longest, /, **options):
                if "parts" in options:
                    done[self.entry].extend(f"{name} {part}" for part in options["parts"])
                else:
                    done[self.entry].append(" ".join(filter(None, (name, options.get("play")))))
                if options.get("quality"):
                    done[self.entry].append(f"quality {options['play']}")
                return name not in fails

            def start(self, measure=None, play=False):
                done[self.entry].append((measure or "start") + " and plays" * play)
                return True

            def settled(self, age): pass

            def disk(self):
                done[self.entry].append("disk")

            def create(self): pass
            def keep_log(self, when=""): pass
            def setup_code(self): pass
            def say(self, what): pass

        dry, real = Dry(), run.docker
        # What is left of Docker in it is stopping the server between two starts.
        run.docker = lambda *words, **options: self.assertEqual(words[0], "stop")
        Entry = type("Entry", (str,), {"container": "msb-test"})
        try:
            for dry.entry in map(Entry, servers):
                dry.server()
        finally:
            run.docker = real
        return done

    def needed(self, *names):
        steps = set().union(*(STEPS[name] for name in names))
        # What was sent is looked at once: in the test of its speed, where there is one.
        return steps - {f"served {kind}" for kind in ("remux", "transcode", "hdr") if f"streams {kind}" in steps}

    def without_the_rest(self, steps):
        return set(steps) - {"start", "setup", "warm_up", "files"}

    def test_every_test_runs_alone_and_with_any_other(self):
        self.assertEqual(set(STEPS), set(tests.ALL))
        for one in tests.ALL:
            for other in tests.ALL:
                with self.subTest(f"{one},{other}"):
                    done = self.steps(one, other)["plex"]
                    self.assertEqual(self.without_the_rest(done), self.needed(one, other))
                    # Nothing of the library is in memory, and all of the films are.
                    self.assertEqual(done.count("files"), ("scan" in done) + tests.needs_films([one, other]))

    def test_a_group_is_all_of_its_parts(self):
        for group, parts in tests.TESTS.items():
            whole = self.steps(group)
            self.assertEqual(whole, self.steps(*(f"{group}.{part}" if part else group for part in parts)))
            self.assertEqual(whole, self.steps(group, *(f"{group}.{part}" for part in list(parts)[:1] if part)))
        self.assertEqual(self.without_the_rest(self.steps(*tests.TESTS)["plex"]), self.needed(*tests.ALL))

    def test_any_number_of_servers_has_the_same_done_to_each(self):
        kinds = sorted(SERVERS)
        more = {"server": {f"plex-{number}": {"type": "plex"} for number in range(4)}}
        for servers in (kinds[:1], kinds[3:], kinds[1:4], kinds, [*kinds, *more["server"]]):
            done = self.steps("library.scan", "playback.direct", servers=servers, changes=[more])
            self.assertEqual(list(done), list(servers))
            self.assertEqual(len({tuple(steps) for steps in done.values()}), 1)

    def test_films_are_tested_when_the_scan_fails(self):
        done = self.steps("browsing", "playback.direct", fails=("scan",))["plex"]
        self.assertIn("playback direct", done)
        self.assertNotIn("browse_busy", done)

    def test_what_was_chosen_is_said_shortly(self):
        self.assertEqual(tests.described(list(tests.TESTS)), "all")
        self.assertEqual(tests.described(["idle", "playback.hdr", "library.scan", "library.rescan", "library.new"]),
                         "library, playback.hdr, idle")

    def test_the_command_line_takes_names_as_people_write_them(self):
        said = []
        real, cli.doctor = cli.doctor, lambda words: said.append(cli.configured(words)) or 0
        try:
            self.assertEqual(cli.main(["doctor", "-p", "quick", "--servers", "Plex, emby", "--tests", "Playback.HDR,idle"]), 0)
        finally:
            cli.doctor = real
        self.assertEqual((said[0]["servers"], said[0]["tests"]), (["plex", "emby"], ["playback.hdr", "idle"]))
        with open(os.devnull, "w") as nowhere, contextlib.redirect_stderr(nowhere):
            self.assertEqual(cli.main(["doctor", "--servers", ""]), 1)

    def test_what_isnt_tested_has_no_say(self):
        config.load(changes=[{"tests": ["playback"]}, "library.videos=10"])
        for change in ("library.added=0", "library.movies_folder='/'"):
            with self.subTest(change), self.assertRaisesRegex(config.ConfigError, "library.new needs"):
                config.load(changes=[{"tests": ["library.new"]}, change])


class Media(unittest.TestCase):
    def test_a_library_has_as_many_videos_as_asked_for(self):
        for videos in (500, 777, 2000, 20000):
            movies, shows = media.plan(videos, 0.4, 5, 10)
            self.assertEqual(movies + shows * 50, videos)
            self.assertAlmostEqual(movies / videos, 0.4, delta=0.06)

    def test_copies_are_files_of_their_own_that_still_play(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(f"{folder}/one", "wb") as file:
                file.write(b"film" * 1000)
            for kind in media.KINDS:
                media.copy(f"{folder}/one", f"{folder}/a", media.padding(kind, "a"))
                media.copy(f"{folder}/one", f"{folder}/b", media.padding(kind, "b"))
                with open(f"{folder}/a", "rb") as a, open(f"{folder}/b", "rb") as b:
                    first, second = a.read(), b.read()
                self.assertNotEqual(first, second)
                self.assertTrue(first.startswith(b"film" * 1000))
                self.assertEqual(len(first), len(second))

    def test_padding_is_one_whole_element(self):
        self.assertEqual(media.padding("mkv", "x")[:3], b"\xec\x40\x80")
        self.assertEqual(len(media.padding("mkv", "x")), 3 + 128)
        box = media.padding("mp4", "x")
        self.assertEqual((int.from_bytes(box[:4]), box[4:8]), (len(box), b"free"))
        self.assertEqual(len(media.padding("ts", "x")), 188)
        chunk = media.padding("avi", "x")
        self.assertEqual((chunk[:4], int.from_bytes(chunk[4:8], "little")), (b"JUNK", len(chunk) - 8))

    def test_other_settings_make_another_library(self):
        folders = {media.library_folder(config.load(changes=[change])["library"])
                   for change in ("library.videos=2000", "library.videos=3000", "library.movies=0.5", "library.mix.mp4-h264-aac=1")}
        self.assertEqual(len(folders), 4)


class Client(unittest.TestCase):
    def test_playlists(self):
        said = parse_m3u8('#EXTM3U\n#EXT-X-MAP:URI="init.mp4"\n#EXTINF:6.006,\n1.m4s?a=b\n#EXTINF:4,\n/x/2.m4s\n#EXT-X-ENDLIST\n',
                          "/play/7/index.m3u8")
        self.assertEqual([(part.url, part.seconds) for part in said.segments], [("/play/7/1.m4s?a=b", 6.006), ("/x/2.m4s", 4)])
        self.assertEqual((said.init, said.ended, said.variants), ("/play/7/init.mp4", True, []))
        said = parse_m3u8("#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1\nmain.m3u8\n", "/a/master.m3u8")
        self.assertEqual((said.variants, said.segments, said.ended), (["/a/main.m3u8"], [], False))

    def test_addresses(self):
        head, name = b"ms\x81\x80\0\1\0\1\0\0\0\0", b"\x03msb\0\0\1\0\1"
        answer = b"\0\1\0\1\0\0\2X\0\4\xc0\xa8\x93\x03"
        self.assertEqual(first_address(head + name + b"\x03msb\0" + answer), "192.168.147.3")
        self.assertEqual(first_address(head + name + b"\xc0\x0c" + answer), "192.168.147.3")
        self.assertIsNone(first_address(b"ms\x81\x83\0\1\0\0\0\0\0\0" + name))
        self.assertIsNone(first_address(head + name))

    def test_counters_are_found_however_docker_was_set_up(self):
        for where in ("docker/abc", "system.slice/docker-abc.scope", "user.slice/user-1.slice/docker-abc.scope"):
            with tempfile.TemporaryDirectory() as root:
                os.makedirs(f"{root}/{where}")
                for name in ("cpu.stat", "memory.stat"):
                    open(f"{root}/{where}/{name}", "w").close()
                self.assertEqual(find_cgroup("abc", root), f"{root}/{where}")


    def test_what_was_used_is_what_the_counters_went_up_by(self):
        with tempfile.TemporaryDirectory() as folder:
            def count(cpu, memory, read):
                for name, said in (("cpu.stat", f"usage_usec {cpu}\nuser_usec 0\n"), ("memory.stat", f"anon {memory}\nfile 9\nshmem 5\n"),
                                   ("io.stat", f"254:0 rbytes={read} wbytes=7 rios=1\n254:16 rbytes=1 wbytes=0\n")):
                    with open(f"{folder}/new", "w") as file:
                        file.write(said)
                    os.replace(f"{folder}/new", f"{folder}/{name}")
            count(1_000_000, 100, 50)
            meter = Meter(folder, every=60)
            count(3_500_000, 300, 80)
            used = meter.end()
        self.assertEqual((used.cpu, used.memory, used.read, used.written), (2.5, 305, 30, 0))

    def test_when_a_server_last_worked(self):
        meter = Meter.__new__(Meter)
        meter.history = [(0, 0), (1, 0.9), (2, 1.8), (3, 1.81), (4, 1.82)]
        self.assertEqual(meter.worked(), 2)
        meter.history = [(0, 0), (1, 0.01)]
        self.assertEqual(meter.worked(), 0)


class OwnServers(unittest.TestCase):
    def test_new_writes_an_adapter_that_has_every_method(self):
        with tempfile.TemporaryDirectory() as folder, unittest.mock.patch.object(cli, "ADAPTERS", folder), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["new", "my-server", "--image", "mine:dev", "--port", "9000"]), 0)
            # It doesn't write over one that is there, nor takes another's name.
            self.assertEqual(cli.main(["new", "my-server"]), 1)
            self.assertEqual(cli.main(["new", "plex"]), 1)
            self.assertEqual(cli.main(["new", "../plex2"]), 1)
            found, broken = load_own(folder)
        own = found["my-server"]
        self.assertEqual((own.kind, own.name, own.image, own.port, own.own, broken),
                         ("my-server", "My Server", "mine:dev", 9000, True, {}))
        asked = {name for name, value in vars(Server).items() if callable(value) and not name.startswith("_")}
        self.assertEqual(asked - set(vars(own)), {"jump"})

    def test_one_that_is_half_written_keeps_nobody_from_testing_the_others(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {
                "half": "class Half(", "none": "x = 1", "Big": "", "plex": "",
                "good": "from msbench.servers.pley import Pley\n\n\nclass Fork(Pley):\n    name = 'Fork'\n",
            }.items():
                with open(f"{folder}/{name}.py", "w") as file:
                    file.write(text)
            found, broken = load_own(folder)
        self.assertEqual(list(found), ["good"])
        self.assertEqual(set(broken), {"half", "none", "Big", "plex"})
        self.assertIn("line 1", broken["half"])
        with unittest.mock.patch.dict(config.BROKEN, broken), self.assertRaisesRegex(config.ConfigError, "adapters/half.py can't be used"):
            config.load(changes=[{"servers": ["half"]}])
        self.assertEqual(config.DEFAULTS["servers"], sorted(SERVERS))

    def test_a_trial_says_what_is_wrong_and_where(self):
        said = []

        def unwritten():
            raise NotImplementedError

        def looks():
            raise trial.Look("maybe")

        job = type("Job", (), {"server": None})()
        with unittest.mock.patch.object(trial, "emit", lambda measure, value, **detail: said.append((value, detail["says"]))):
            check = trial.Checks(job)
            self.assertEqual([check("it", does) for does in (lambda: {"token": "secret"}, looks, unwritten, lambda: trial.need(False, "no"), lambda: 1 / 0)],
                             [True, True, False, False, False])
        self.assertEqual(said, [(True, ""), (None, "maybe"), (False, "it isn't written yet"), (False, "no"),
                                (False, "ZeroDivisionError: division by zero")])

    def test_a_result_has_the_command_that_repeats_it(self):
        def again(words):
            said = []
            with unittest.mock.patch.object(cli, "start", lambda said_: said.append(cli.configured(said_)) or 0):
                cli.main(shlex.split(words)[1:])
            return said[0]

        for profile, changes, words in (
            ("standard", [], "./bench run"), ("quick", [], "./bench run -p quick"),
            ("quick", ["rounds=3", {"servers": ["plex", "silo"]}], "./bench run -p quick --servers plex,silo --rounds 3"),
            ("large", [{"tests": ["library.scan", "playback"]}, "films.minutes=5"], None),
            ("standard", ["library.mix={mkv-h264-aac=3, mkv-av1-opus=1}", "limits.memory=6g", "playback.runs=2"], None),
            ("standard", ["server.before={type='plex', image='plex:1', name='It was'}", {"servers": ["before", "plex"]}], None),
        ):
            config_ = config.load(None, profile, changes)
            said = config.command(config_)
            with self.subTest(said):
                self.assertEqual(said, words or said)
                self.assertEqual(again(said), config_)

    def test_the_command_keeps_what_is_the_testers_own(self):
        with tempfile.TemporaryDirectory() as folder:
            said = config.command(config.load(None, "quick", [
                f"library.movies_folder='{folder}'", "library.search=secretword",
                "server.plex={env={CLAIM='secret'}, docker_args=['-v', 'secretfolder:/x'], image='plex:2'}"]))
        self.assertNotIn("secret", said)
        self.assertNotIn(folder, said)
        self.assertIn("library.movies_folder=...", said)
        self.assertIn('image = "plex:2"', said)

    def test_the_commit_is_the_benchmarks_own(self):
        with tempfile.TemporaryDirectory() as folder:
            def git(*words):
                subprocess.run(["git", "-C", folder, "-c", "user.name=x", "-c", "user.email=x@example.org", *words], check=True, capture_output=True)

            os.mkdir(f"{folder}/copy")
            with unittest.mock.patch.object(run, "ROOT", folder):
                self.assertEqual(run.commit(), {"commit": ""})
                git("init")
                with open(f"{folder}/file", "w") as file:
                    file.write("a")
                git("add", "file")
                git("commit", "-m", "x")
                self.assertRegex(run.commit()["commit"], "^[0-9a-f]{40}$")
                self.assertNotIn("changed", run.commit())
                with open(f"{folder}/file", "w") as file:
                    file.write("b")
                self.assertTrue(run.commit()["changed"])
            with unittest.mock.patch.object(run, "ROOT", f"{folder}/copy"):
                self.assertEqual(run.commit(), {"commit": ""})

    def test_the_longest_list_of_an_answer(self):
        for text, most in (('{"items": [{"id": 1, "tags": ["a", "b", "c"]}, {"id": 2}]}', 2), ('{"items": []}', 0), ("<xml/>", None),
                           ('[{"list": [{}, {}, {}]}]', 3)):
            self.assertEqual(trial.longest(text), most)

    def test_a_trials_settings_are_sound(self):
        config.load(None, "quick", [trial.SETTINGS, {"servers": ["plex"]}])

    def test_pictures_are_known_by_their_first_bytes(self):
        for data in (b"\xff\xd8\xff\xe0", b"\x89PNG\r\n", b"RIFF1234WEBPVP8 ", b"\0\0\0\x20ftypavif"):
            self.assertTrue(trial.is_picture(data))
        self.assertFalse(trial.is_picture(b"<html>no such picture</html>"))


class Servers(unittest.TestCase):
    def test_each_says_what_it_needs_to(self):
        for kind, server in SERVERS.items():
            with self.subTest(kind):
                self.assertEqual(server.kind, kind)
                self.assertTrue(server.name and server.image and server.port and server.data)
                server("127.0.0.1")


class Runs(unittest.TestCase):
    def test_what_is_noted_says_nothing_of_who_ran_it(self):
        with tempfile.TemporaryDirectory() as folder:
            said = config.load(changes=[f"library.movies_folder='{folder}'", "server.plex.env={PLEX_CLAIM='secret'}"])
            shared = json.dumps(run.without_folders(said))
        self.assertNotIn(folder, shared)
        self.assertNotIn("secret", shared)
        self.assertIn("PLEX_CLAIM", shared)

    def test_dockers_times_are_read_whole(self):
        self.assertAlmostEqual(run.timestamp("2030-01-01T00:00:01.123456789Z") % 60, 1.123456789, places=5)
        self.assertEqual(run.timestamp("2030-01-01T00:00:01Z") % 60, 1)

    def test_no_server_always_has_the_same_place(self):
        servers = ["emby", "jellyfin", "plex", "pley", "silo"]
        rounds = [run.order(servers, number) for number in range(1, 11)]
        for said in rounds:
            self.assertEqual(sorted(said), servers)
        for server in servers:
            places = [said.index(server) for said in rounds]
            self.assertEqual(sum(places), 20)
            self.assertEqual([first + second for first, second in zip(places[::2], places[1::2])], [4] * 5)
        self.assertEqual(len({said[0] for said in rounds}), 5)

    def test_what_is_usual_isnt_told_by_the_odd_moment(self):
        self.assertEqual(results.usual([1000]), 1000)
        self.assertEqual(results.usual([1000] * 12 + [400] * 5 + [1900]), 1000)

    def test_what_runs_beside_docker_is_what_it_didnt_use(self):
        computer = run.Computer.__new__(run.Computer)
        computer.seen = [(0, 9.0), (10, 9.0), (11.5, 6.0), (12.5, 8.0)]
        self.assertEqual(computer.beside(10, 4.5), 2.5)
        self.assertEqual(computer.beside(10, 9), 0)
        self.assertIsNone(computer.beside(12, 1))
        self.assertIsNone(computer.beside(10, None))

    def test_what_a_run_cant_do_without_is_said(self):
        fine = {"CgroupVersion": "2", "MemoryLimit": True, "NCPU": 8, "MemTotal": 16e9}
        self.assertEqual(cli.lacking(config.load(), fine), [])
        for change, says in (({"CgroupVersion": "1"}, "cgroup v1"), ({"MemoryLimit": False}, "Raspberry"), ({"NCPU": 2}, "limits.cpus"),
                             ({"MemTotal": 5e9}, "limits.memory")):
            found = cli.lacking(config.load(), fine | change)
            self.assertEqual(len(found), 1)
            self.assertIn(says, found[0])

    def test_the_newest_version_is_pulled_and_an_own_one_isnt_needed_to(self):
        said, real = [], (run.docker, run.has_image)

        def pull(image, own=False):
            entry = run.Entry("emby", {"image": image})
            entry.type = type("Own", (entry.type,), {"own": own})
            entry.pull(said.append)

        def unreachable(*words, **options):
            raise run.DockerError("no such repository")

        try:
            run.docker, run.has_image = unreachable, lambda image: image == "mine:dev"
            pull("mine:dev")
            with self.assertRaises(run.DockerError):
                pull("nobodys:latest")
            with self.assertRaisesRegex(run.DockerError, "docker build -t unbuilt:dev"):
                pull("unbuilt:dev", own=True)
            run.docker = lambda *words, **options: said.append(words)
            pull("emby/embyserver:latest")
            # Another's image could have the name of one that was built here.
            pull("mine:dev", own=True)
        finally:
            run.docker, run.has_image = real
        self.assertIn(("pull", "-q", "emby/embyserver:latest"), said)
        self.assertNotIn(("pull", "-q", "mine:dev"), said)

    def test_two_runs_at_once_are_refused(self):
        with run.only_one("msb-test"), self.assertRaisesRegex(run.DockerError, "running already"):
            run.only_one("msb-test")
        run.only_one("msb-test").close()

    def test_the_load_generator_keeps_off_the_servers_cores(self):
        alone = "\n".join(map(str, range(12)))
        self.assertEqual(run.other_cores(range(12), 4, alone), list(range(4, 12)))
        for twins in ("\n".join(f"{core % 8},{core % 8 + 8}" for core in range(16)),
                      "\n".join(f"{core % 8},{core % 8 + 8}" for core in range(16)) + "\n"):
            self.assertEqual(run.other_cores(range(16), 4, twins), [4, 5, 6, 7, 12, 13, 14, 15])
        self.assertEqual(run.other_cores(range(8), 4, "\n".join(f"{core // 2 * 2}-{core // 2 * 2 + 1}" for core in range(8))), [4, 5, 6, 7])
        # Better the other half of a server's core than sharing one.
        self.assertEqual(run.other_cores(range(8), 4, "\n".join(f"{core % 4},{core % 4 + 4}" for core in range(8))), [4, 5, 6, 7])


class WhatWasSent(unittest.TestCase):
    right = {"video": "h264", "height": 1080, "transfer": "bt709", "audio": "aac", "channels": 2, "kbps": 9000}

    def test_what_was_asked_for_is_fine(self):
        self.assertEqual(picture.problems("hdr", self.right, Server.no_hdr), [])

    def test_less_or_more_than_that_is_said(self):
        for change, says in (({"transfer": "smpte2084"}, "HDR conversion"), ({"channels": 6}, "6 channels"),
                             ({"video": "hevc"}, "hevc"), ({"height": 2160}, "2160 lines"), ({"height": 480}, "only 480"),
                             ({"kbps": 20000}, "20000 kbit/s"), ({"audio": "ac3"}, "ac3")):
            with self.subTest(change):
                found = picture.problems("hdr", self.right | change, Server.no_hdr)
                self.assertEqual(len(found), 1)
                self.assertIn(says, found[0])


if __name__ == "__main__":
    unittest.main()
