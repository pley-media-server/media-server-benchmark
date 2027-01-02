"""The reports and the shared results."""

import copy
import json
import os
import re
import tempfile
import unittest

from msbench import charts, config, measures, method, report, share, sheet, site, tests
from msbench import page as pages
from msbench.page import page
from msbench.player import KINDS
from msbench.results import Results, called, span, step_of
from msbench.servers import SERVERS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINE = {"video": "h264", "width": 1920, "height": 1080, "transfer": "", "audio": "aac", "channels": 2, "kbps": 9000, "problems": []}


def write(folder, lines, finished=True, **changes):
    servers = {name: {"name": name.title(), "type": name, "image": f"{name}:1", "digest": "sha256:0", "notes": ["<b>"]}
               for name in ("emby", "plex")}
    with open(f"{folder}/environment.json", "w") as file:
        json.dump({
            "benchmark": "1", "method": 1, "commit": "", "date": "2030-01-01", "processor": "Maker(R) A9 CPU @ 3 GHz",
            "architecture": "arm64", "docker_cores": 8, "docker_memory": 8e9, "docker": "1", "system": "Linux", "host": "Linux",
            "load_generator_apart": True, "tools": {"wrk": "4"}, "servers": servers, "config": config.load(), **changes,
        }, file)
    lines = [{"round": 1, **line} for line in lines]
    # Each was tested to the end in every round that has a line of it.
    ends = [{"server": server, "round": round, "measure": "finished", "value": 1}
            for server, round in dict.fromkeys((line["server"], line["round"]) for line in lines) if finished]
    with open(f"{folder}/results.jsonl", "w") as file:
        file.writelines(json.dumps(line) + "\n" for line in [*lines, *ends])


def everything(server, worse=1.0):
    """A figure of each kind that is taken."""
    plays = ("direct", "remux", "transcode")
    names = [*measures.MEASURES, *(f"{what}.{play}" for what in measures.PLAYS for play in plays),
             *(f"{what}.{play}.1" for what in ("speed", "cost", "memory") for play in plays[1:])]
    for name in names:
        said = measures.measure(name)
        value = {"bytes": 1e8, "s": 2.0, "ms": 0.05}.get(said.unit, 10.0)
        yield {"server": server, "measure": name, "value": value / worse if said.more_is_better else value * worse}


class Reports(unittest.TestCase):
    def test_a_report_has_medians_and_says_what_failed(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [
                *({"server": "plex", "measure": "start.direct", "value": value} for value in (0.01, 0.03, 0.02)),
                {"server": "emby", "measure": "error", "value": None, "detail": {"step": "scan", "error": "<script>"}},
                {"server": "plex", "measure": "scan.listed", "value": 2.5, "detail": {"curve": [[0, 0], [2.5, 500]], "count": 500}},
                {"server": "plex", "measure": "served.hdr", "value": None, "detail": {
                    **FINE, "problems": ["HDR conversion isn't available"], "frame": "'><script>planted"}},
                {"server": "plex", "measure": "restless", "value": None, "detail": {"step": "streams", "play": "remux", "cores": 1}},
            ])
            with open(report.write(folder)) as file:
                page = file.read()
            with open(f"{folder}/summary.json") as file:
                said = json.load(file)["measures"]["start.direct"]["servers"]
            text = sheet.sheet(Results(folder))
        self.assertEqual(said, {"plex": {"median": 0.02, "lowest": 0.01, "highest": 0.03, "times": 3}})
        for shown in (page, text):
            self.assertIn("HDR conversion isn", shown)
            self.assertIn("still busy", shown)
            self.assertIn("&lt;script", shown)
            self.assertNotIn("planted", shown)
        self.assertIn("No result", page)

    def test_every_measure_is_explained(self):
        for kind in KINDS:
            for what in measures.PLAYS:
                self.assertIsNotNone(measures.measure(f"{what}.{kind}"))
        self.assertIsNone(measures.measure("start.hdr.said"))

    def test_every_section_says_how_and_what_to_watch_for(self):
        self.assertEqual(list(method.TESTS), list(measures.SECTIONS))
        for said in method.TESTS.values():
            self.assertTrue(said["how"] and said["caveats"])

    def test_the_methodology_says_what_the_reports_say(self):
        with open(f"{ROOT}/docs/METHODOLOGY.md") as file:
            said = file.read()
        self.assertEqual(said, method.written(said), "python3 -m msbench.method writes it")
        self.assertIn(method.METHOD, method.VERSIONS)

    def test_figures_are_read_easily(self):
        for value, unit, says in (
            (0.0042, "ms", "4.2 ms"), (1.5, "ms", "1.50 s"), (0.25, "ms", "250 ms"), (75, "s", "1 min 15 s"), (7.123, "s", "7.12 s"),
            (4000, "s", "1 h 6 min"), (2.5e9, "bytes", "2.50 GB"), (3e6, "bytes", "3.0 MB"), (3e7, "bytes", "30 MB"),
            (0, "bytes", "0 MB"), (0.031, "core", "3.1%"), (2.5, "cores", "2.50"),
        ):
            self.assertEqual(measures.shown(value, unit), says)

    def test_a_busy_computer_isnt_taken_for_a_slow_server(self):
        def said(step, pace, others=0.1, server="plex"):
            return {"server": server, "measure": "pace", "value": pace, "detail": {"step": step, "others": others}}

        with tempfile.TemporaryDirectory() as folder:
            write(folder, [said("scan", 990), said("browse", 900), said("idle", 1020, server="emby")])
            self.assertEqual(Results(folder).disturbed(), [])
            other = said("streams", 1000)
            other["detail"]["beside"] = 3
            write(folder, [said("scan", 600), said("browse", 990, 2.5, "emby"), said("idle", 700), other, said("add", 1000)], load=0.8)
            found = Results(folder).disturbed()
            steps = [said(f"step {number}", 1000) for number in range(8)]
            for line, wait in zip(steps, (3, 2, 4, 3, 90, 9, 3, 15)):
                line["detail"]["disk"] = wait
            write(folder, steps)
            waited = Results(folder).disturbed()
            for line in steps:
                line["detail"]["disk"] = 25
            write(folder, steps)
            # One that is always slow is the computer's own.
            self.assertEqual(Results(folder).disturbed(), [])
        self.assertEqual(len(waited), 1)
        self.assertTrue(waited[0].endswith(". Plex: step 4, step 7"), waited)
        self.assertEqual(len(found), 4)
        self.assertTrue(found[3].endswith(". Plex: streams"), found[3])
        self.assertIn("when the run began", found[0])
        self.assertTrue(found[1].endswith(". Plex: scan, at rest"), found[1])
        self.assertTrue(found[2].endswith(". Emby: browsing"), found[2])

    def test_steps_have_the_names_that_people_know(self):
        for step, says in (("streams hdr 2", "4K HDR to 1080p with 2 streams"), ("streams remux 1", "sound converted with 1 stream"),
                           ("playback direct", "playback (original file)"), ("start fresh", "first start"), ("rescan", "rescan")):
            self.assertEqual(called(step), says)

    def test_figures_from_a_busy_computer_say_so(self):
        def pace(round, step, beside=0, disk=2):
            return {"server": "plex", "round": round, "measure": "pace", "value": 1000, "detail": {"step": step, "others": 0, "beside": beside, "disk": disk}}

        names = ("start.direct", "memory.hdr.1", "speed.hdr.1", "browse.home", "posters.again", "load.grid", "scan.done", "idle.cpu")
        lines = [{"server": server, "round": round, "measure": name, "value": 0.1} for server in ("plex", "emby") for round in (1, 2, 3) for name in names]
        steps = [pace(round, step, 6 if (round, step) in ((2, "playback direct"), (1, "browse"), (3, "browse")) else 0, 90 if step == "streams hdr 1" else 2)
                 for round in (1, 2, 3) for step in ("playback direct", "streams hdr 1", "browse", "browse_many", "scan", "idle")]
        with tempfile.TemporaryDirectory() as folder:
            write(folder, lines + steps)
            results = Results(folder)
        self.assertEqual([name for name in names if results.beside(name, "plex")], ["start.direct", "browse.home", "posters.again"])
        self.assertIn("in 1 of 3 rounds", results.beside("start.direct", "plex"))
        self.assertIn("in 2 of 3 rounds", results.beside("browse.home", "plex"))
        self.assertFalse([name for name in names if results.beside(name, "emby")])
        self.assertIn("* Plex: other programs were using the processor in 1 of 3 rounds", page(results))

    def test_every_figure_that_a_busy_computer_changes_has_its_step(self):
        steps = {"start fresh", "start again", "start library", "scan", "rescan", "add", "browse", "browse_busy", "browse_many", "idle", "direct_stream",
                 *(f"playback {play}" for play in measures.PLAY_NAMES), *(f"streams {play} 1" for play in ("remux", "transcode", "hdr"))}
        for line in everything("plex"):
            self.assertIn(step_of(line["measure"]), {"", *steps}, line["measure"])

    def test_a_range_has_its_unit_once(self):
        for low, high, says in (("6.1 ms", "13 ms", "6.1 to 13 ms"), ("2.1×", "2.2×", "2.1 to 2.2×"), ("980 MB", "1.02 GB", "980 MB to 1.02 GB"),
                                ("59.0 s", "1 min 2 s", "59.0 s to 1 min 2 s"), ("1 min 1 s", "1 min 2 s", "1 min 1 s to 1 min 2 s"), ("88.9", "89.0", "88.9 to 89.0")):
            self.assertEqual(span(low, high), says)

    def test_neither_way_is_better_where_there_is_none(self):
        self.assertEqual(measures.better(measures.measure("use.cores.scan")), "")
        self.assertEqual(measures.better(measures.measure("cores.hdr.2")), "")
        self.assertEqual(measures.better(measures.measure("speed.hdr.2")), "Higher is better.")

    def test_the_overview_has_each_area(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, list(everything("plex")))
            found = Results(folder).headline()
        self.assertEqual({measures.measure(name).section for name in found}, set(measures.SECTIONS))

    def test_figures_for_other_work_are_marked(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [
                {"server": "plex", "measure": "served.hdr", "value": None, "detail": {**FINE, "problems": ["HDR conversion isn't available"]}},
                {"server": "plex", "measure": "speed.hdr.1", "value": 3.0}, {"server": "plex", "measure": "speed.transcode.1", "value": 9.0},
                {"server": "plex", "measure": "memory.hdr.1", "value": 9e8},
            ])
            results = Results(folder)
        self.assertEqual(results.odd("speed.hdr.1", "plex"), "HDR conversion isn't available")
        self.assertEqual(results.odd("memory.hdr.1", "plex"), "HDR conversion isn't available")
        self.assertIsNone(results.odd("speed.transcode.1", "plex"))


class Runs(unittest.TestCase):
    def rounds(self, *rounds, **changes):
        """The results of rounds of these lines."""
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [{**line, "round": number} for number, lines in enumerate(rounds, 1) for line in lines], **changes)
            return Results(folder)

    def test_a_stream_that_was_wrong_in_one_round_is_shown(self):
        fine = list(everything("plex"))
        wrong = {"server": "plex", "measure": "served.transcode", "value": None, "detail": {**FINE, "problems": ["6 channels"]}}
        found = self.rounds([*fine, {**wrong, "detail": FINE}], [*fine, wrong])
        self.assertEqual(found.sent("transcode", "plex")["problems"], ["6 channels"])
        self.assertIn("6 channels", sheet.sheet(found))

    def test_a_run_that_was_stopped_says_so(self):
        fine = list(everything("plex"))
        with tempfile.TemporaryDirectory() as folder:
            write(folder, fine)
            with open(f"{folder}/results.jsonl", "a") as file:
                file.write(json.dumps({"round": 2, **fine[0]}) + "\n")
            found = Results(folder)
        self.assertEqual(found.rounds("plex"), [1])
        self.assertIn("stopped early", str(found.problems()))

    def test_what_the_benchmark_failed_at_isnt_the_servers_fault(self):
        found = self.rounds([*everything("plex"), {"server": "plex", "measure": "error", "value": None, "detail": {
            "step": "vmaf", "play": "transcode", "tool": True, "error": "x"}}])
        self.assertIn(("The benchmark", "round 1, vmaf transcode: x"), found.problems())

    def test_a_file_that_wasnt_sent_as_it_is_marks_its_figures(self):
        found = self.rounds([*everything("plex"), {"server": "plex", "measure": "served.direct", "value": None, "detail": {
            **FINE, "problems": ["its sound is ac3"]}}])
        self.assertEqual(found.odd("direct.rate", "plex"), "its sound is ac3")
        self.assertEqual(found.odd("use.cores.direct", "plex"), "its sound is ac3")
        self.assertIsNone(found.odd("scan.done", "plex"))

    def test_a_run_of_some_tests_says_which(self):
        for chosen in (["playback"], ["playback.direct"], ["library.scan"], ["streaming", "transcoding.transcode"]):
            with self.subTest(chosen), tempfile.TemporaryDirectory() as folder:
                asked = [re.compile(tests.ALL[name].figures) for name in tests.chosen(chosen)]
                write(folder, [line for line in everything("plex") if any(one.fullmatch(line["measure"]) for one in asked)],
                      config=config.load(changes=[{"tests": chosen}]))
                results = Results(folder)
                self.assertEqual(results.facts()["Tests"], tests.described(chosen))
                self.assertIn("Only compare this with runs of the same tests", sheet.sheet(results))
                report.write(folder)

    def test_a_library_of_ones_own_says_who_found_less(self):
        said = copy.deepcopy(config.load())
        said["library"]["movies_folder"] = "(a library of their own)"
        listed = [{"server": server, "measure": "scan.listed", "value": 1, "detail": {"curve": [[0, 0]], "count": count}}
                  for server, count in (("plex", 1000), ("emby", 4000))]
        self.assertIn(("Plex", "it found 1,000 videos, while another server found 4,000"), self.rounds(listed, config=said).problems())

    def test_no_report_ranks_the_servers(self):
        found = self.rounds([*everything("plex"), *everything("emby", 2.0)])
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [*everything("plex"), *everything("emby", 2.0)])
            with open(report.write(folder)) as file:
                page = file.read()
        for shown in (page, sheet.sheet(found), json.dumps(found.summary())):
            self.assertNotRegex(shown.lower(), r"\bscores?\b|\bwinner\b|\bbest server\b")

    def test_reports_take_any_number_of_servers(self):
        for count in (1, 2, 3, 8, 9):
            names = [f"server-{number}" for number in range(count)]
            servers = {name: {"name": name, "type": "plex", "image": "plex:1", "digest": "sha256:0", "notes": []} for name in names}
            with self.subTest(count), tempfile.TemporaryDirectory() as folder:
                write(folder, [line for name in names for line in everything(name, 2.0)], servers=servers)
                with open(report.write(folder)) as file:
                    page = file.read()
                text = sheet.sheet(Results(folder))
                self.assertEqual("each with 4 processor cores" in page, count > 1)
                self.assertEqual("each with 4 cores" in text, count > 1)
                for name in names:
                    self.assertIn(name, page)
                    self.assertIn(name, text)

    def test_a_server_has_its_color_whoever_else_is_there(self):
        def colors(*names):
            servers = type("Servers", (), {"servers": {name: name for name in names}})
            return {name: charts.color(servers, name) for name in names}

        everyone = colors(*sorted(SERVERS))
        self.assertEqual(len(set(everyone.values())), len(SERVERS))
        for name in SERVERS:
            self.assertEqual(colors(name)[name], everyone[name])
        more = colors("plex-next", "plex", "jellyfin-next")
        self.assertEqual(more["plex"], everyone["plex"])
        self.assertFalse({more["plex-next"], more["jellyfin-next"]} & set(everyone.values()))
        self.assertEqual(len(set(colors("emby", *(f"emby-{number}" for number in range(7))).values())), 8)

    def test_two_servers_of_one_name_can_be_told_apart(self):
        servers = {key: {"name": "Plex", "type": "plex", "image": "plex:1", "digest": "sha256:0", "notes": []} for key in ("plex", "next")}
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [*everything("plex"), *everything("next")], servers=servers)
            self.assertEqual(Results(folder).servers, {"plex": "Plex (plex)", "next": "Plex (next)"})

    def test_two_versions_of_a_server_can_be_told_apart(self):
        self.assertNotEqual(charts.label("Jellyfin 10.11.5"), charts.label("Jellyfin 10.11.6"))
        self.assertTrue(charts.label("A server with a name that never ends").endswith("…"))


class Shared(unittest.TestCase):
    def test_pley_is_linked_at_the_top_and_at_the_foot(self):
        for home in ("", "./"):
            for part in (pages.header(home, "somebody/bench"), pages.footer(home, "somebody/bench", "master")):
                self.assertEqual(part.count("href='https://pley.media'"), 1)

    def test_links_to_github_open_in_a_new_tab(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, everything("plex"))
            html = page(Results(folder), "./")
        with open(f"{ROOT}/msbench/web/home.html") as file:
            html += file.read().replace("{{repository}}", "https://github.com/somebody/bench")
        links = re.findall(r"<a [^>]*href=['\"]https://github\.com[^>]*>", html)
        self.assertGreater(len(links), 5)
        self.assertEqual([link for link in links if not re.search(r"target=['\"]_blank['\"] rel=['\"]noopener['\"]", link)], [])

    def test_the_best_figure_of_a_row_is_shaded_unless_it_cant_be_compared(self):
        names = ("one", "two", "three", "four")
        servers = {name: {"name": name.title(), "type": "plex", "image": "x", "digest": "y", "notes": []} for name in names}
        figures = {
            "start.hdr": (1.0, 2.0, 2.0004, 3.0), "speed.transcode.1": (4.0, 9.0, 2.0, 1.0),  # One is a server that didn't send what was asked for.
            "start.direct": (2.0, 2.0, 2.0, 2.0), "use.cores.scan": (1.0, 2.0, 3.0, 4.0)}
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [
                *({"server": server, "measure": name, "value": value} for name, values in figures.items() for server, value in zip(names, values)),
                {"server": "one", "measure": "served.hdr", "value": None, "detail": {**FINE, "problems": ["it stayed HDR"]}}], servers=servers)
            results = Results(folder)
            self.assertEqual(pages.places(results, "start.hdr"), {"two": 0, "three": 0, "four": 1})
            self.assertEqual(pages.places(results, "speed.transcode.1"), {"two": 0, "one": 1, "three": 2, "four": 3})
            self.assertEqual((pages.places(results, "start.direct"), pages.places(results, "use.cores.scan")), ({}, {}))
            row = re.search(r"<tr><th scope='row'>4K HDR to 1080p: first picture</th>.*?</tr>", page(results)).group()
            self.assertEqual(re.findall(r"data-server='(\w+)'[^>]*class='best'", row), ["two", "three"])

    def test_a_note_is_told_with_the_run_and_not_at_the_top(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, everything("plex"), note="A small computer")
            html = page(Results(folder))
        self.assertEqual(html.count("A small computer"), 1)
        self.assertGreater(html.index("A small computer"), html.index("id='run'"))

    def add(self, lines=None, note="", **changes):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(f"{root}/run/logs")
            write(f"{root}/run", lines or [*everything("plex"), *everything("emby", 2.0)], **changes)
            target = share.add(f"{root}/run", note, f"{root}/results")
            files = {os.path.relpath(os.path.join(at, name), f"{root}/results") for at, _, names in os.walk(f"{root}/results") for name in names}
            with open(f"{target}/README.md") as page, open(f"{root}/results/README.md") as index, open(f"{target}/environment.json") as said:
                return os.path.basename(target), files, page.read(), index.read(), json.load(said)

    def test_a_result_has_its_page_charts_and_place_in_the_list(self):
        name, files, page, index, _ = self.add(note="A small computer")
        self.assertEqual(name, "2030-01-01-maker-a9")
        self.assertLessEqual({"README.md", *(f"{name}/{file}" for file in (
            "README.md", "report.html", "summary.json", "results.csv", "results.jsonl", "environment.json",
            "charts/glance-light.svg", "charts/glance-dark.svg"))}, files)
        self.assertFalse([file for file in files if "logs" in file])
        self.assertIn("> A small computer", page)
        self.assertIn(f"({name}/README.md)", index)

    def test_what_is_somebodys_isnt_shared(self):
        said = copy.deepcopy(config.load())
        said["library"] |= {"movies_folder": "(a library of their own)", "search": "secretword"}
        said["server"] = {"plex": {"docker_args": [
            "--device", "/dev/dri", "-v", "secretfolder:/x", "--env=CLAIM=secret", "--volume=/srv/secret:/x", "/dev/disk/by-id/secret"]}}
        lines = [*everything("plex"), {"server": "emby", "measure": "error", "value": None,
                                       "detail": {"step": "browse", "error": "RuntimeError: /own/Movies/Secretfilm answered 404"}}]
        *_, page, index, environment = self.add(lines, config=said, something_new="secretthing")
        everywhere = page + index + json.dumps(environment)
        self.assertNotIn("secret", everywhere.lower())
        self.assertIn("/dev/dri", everywhere)
        self.assertIn("--volume", everywhere)

    def test_versions_arent_taken_for_addresses(self):
        for fine in ("4.10.3.0", "10.11.5", "5.10.16.3-microsoft-standard-WSL2", "10.0.26100", "/media/library-500-abcdef01/Movies"):
            self.assertIsNone(share.PRIVATE.search(json.dumps(fine)), fine)
        for found in ("10.0.0.5", "http://172.18.0.3:8096", "nas.local", "fe80::1c2", "C:\\Users\\anna", "/Volumes/Media", "/srv/films",
                      "/media/anna/disk"):
            self.assertIsNotNone(share.PRIVATE.search(json.dumps(found)), found)

    def test_a_server_that_nobody_else_has_is_told_and_isnt_shared(self):
        servers = {"plex": {"name": "Plex", "image": "plex:latest", "digest": "sha256:1", "notes": []},
                   "mine": {"name": "Mine", "image": "mine:dev", "digest": "sha256:2", "notes": [], "own": True}}
        lines = [*everything("plex"), *everything("mine")]
        with tempfile.TemporaryDirectory() as folder:
            write(folder, lines, servers=servers)
            self.assertIn("Mine", [who for who, says in Results(folder).problems() if "the tester's own" in says])
        with self.assertRaisesRegex(share.ShareError, "Mine is only on this computer"):
            self.add(lines, servers=servers)

    def test_folders_and_addresses_are_refused(self):
        for note in ("on /Users/someone/Movies", "mail me@example.org", "the one at 192.168.1.20"):
            with self.subTest(note), self.assertRaises(share.ShareError):
                self.add(note=note)

    def test_the_results_in_the_repository_are_as_they_are_made(self):
        for name in share.shared():
            folder = f"{share.RESULTS}/{name}"
            with self.subTest(name):
                with open(f"{folder}/environment.json") as file:
                    said = json.load(file)
                self.assertLessEqual(set(said), {*share.KNOWN, "note"})
                self.assertFalse(os.path.exists(f"{folder}/logs"))
                for path, content in share.pages(folder).items():
                    with open(f"{folder}/{path}") as file:
                        self.assertEqual(file.read(), content, f"{path}: ./bench add --again makes it")
                for path in os.listdir(folder):
                    if os.path.isfile(f"{folder}/{path}"):
                        with open(f"{folder}/{path}") as file:
                            self.assertIsNone(share.PRIVATE.search(re.sub(r"base64,[^']+", "", file.read())), path)
        with open(f"{share.RESULTS}/README.md") as file:
            self.assertEqual(file.read(), share.index())



class Remarks(unittest.TestCase):
    def results(self, changes={}, **more):
        servers = {key: {"name": key.title(), "type": key, "image": "x", "digest": "y", "notes": []} for key in ("silo", "plex", "pley")}
        servers["silo"].update(more)
        names = ("posters.first", "posters.again", *(f"{what}.{play}.{count}" for what in ("speed", "cost") for play in ("remux", "transcode", "hdr")
                                                     for count in (1, 2, 4)))
        with tempfile.TemporaryDirectory() as folder:
            write(folder, [{"server": key, "measure": name, "value": 0.1} for key in servers for name in names], servers=servers, **changes)
            return Results(folder)

    def test_silos_posters_have_their_note_in_old_results_too(self):
        for more in ({}, {"remarks": dict(SERVERS["silo"].remarks)}):
            said = self.results(**more)
            self.assertEqual((said.mark("posters.first", "silo"), said.mark("posters.first", "plex"), said.mark("posters.again", "silo")), (" *", "", ""))
            note = "* Silo: posters are made ahead of time"
            self.assertIn(note, page(said))
            self.assertIn("\\" + note, sheet.sheet(said))

    def test_pleys_lower_quality_under_load_has_its_note(self):
        said = self.results()
        marked = [name for name in said.values if said.mark(name, "pley")]
        self.assertEqual(sorted(marked), sorted([*(f"{what}.transcode.{count}" for what in ("speed", "cost") for count in (2, 4)),
                                                 *(f"{what}.hdr.{count}" for what in ("speed", "cost") for count in (1, 2, 4))]))

    def test_a_note_can_be_of_any_server_and_is_text(self):
        # One that the tester wrote: in an adapter of their own, or in one of the benchmark's that they changed.
        for changes, more in (({}, {"type": "mine"}), ({"changed": True}, {})):
            self.assertIn("* Silo: a &lt;b&gt;.", page(self.results(changes, remarks={r"posters\.again": "a <b>"}, **more)))

    def test_remarks_are_of_figures_that_there_are(self):
        names = [line["measure"] for line in everything("plex")] + [f"{what}.{play}.{count}" for what in ("speed", "cost") for play in KINDS for count in (1, 2, 4)]
        for kind in SERVERS.values():
            for pattern in kind.remarks:
                self.assertTrue([name for name in names if re.fullmatch(pattern, name)], pattern)


class Site(unittest.TestCase):
    def build(self, *results, **options):
        """The site's files, of these results: {name: (lines, changes)}."""
        with tempfile.TemporaryDirectory() as root:
            for name, lines, changes in results:
                os.makedirs(f"{root}/results/{name}")
                write(f"{root}/results/{name}", lines, **changes)
            self.assertEqual(site.build(f"{root}/site", f"{root}/results", **options), len(results))
            # It can be made again, over the one before.
            site.build(f"{root}/site", f"{root}/results", **options)
            files = {}
            for at, _, names in os.walk(f"{root}/site"):
                for name in names:
                    with open(f"{at}/{name}", "rb") as file:
                        files[os.path.relpath(f"{at}/{name}", f"{root}/site")] = file.read().decode(errors="replace")
            return files

    def data(self, files):
        return json.loads(re.search(r'id="data">(.*?)</script>', files["index.html"], re.S)[1])

    def test_every_result_is_in_the_list_with_its_page_and_files(self):
        files = self.build(("2030-01-01-a", list(everything("plex")), {}), ("2030-02-01-b", [*everything("plex"), *everything("emby", 2.0)], {"note": "Slow disk"}))
        said = self.data(files)
        self.assertEqual([result["page"] for result in said["results"]], ["results/2030-02-01-b/", "results/2030-01-01-a/"])
        self.assertEqual(said["results"][0]["note"], "Slow disk")
        for result in said["results"]:
            page, folder = files[result["page"] + "index.html"], os.path.dirname(result["page"])
            self.assertIn("../../#results", page)
            for name in site.FILES:
                self.assertIn(f"href='{name}'", page)
                self.assertIn(f"{folder}/{name}", files)
            self.assertLessEqual(set(result["figures"]), {one["name"] for one in said["measures"]})
            self.assertIn("scan.done", result["figures"])
            self.assertNotRegex(page, r"href=.[^'\">]*index\.html")
        self.assertNotRegex(files["index.html"], r"href=.[^'\">]*index\.html")
        self.assertNotIn("{{", files["index.html"])

    def test_the_pages_have_the_files_that_they_need(self):
        files = self.build(("2030-01-01-a", list(everything("plex")), {}))
        for name, at in (("index.html", ""), ("results/2030-01-01-a/index.html", "../../")):
            needed = set(re.findall(rf"{re.escape(at)}(assets/[\w.-]+)", files[name]))
            self.assertTrue(needed, name)
            self.assertLessEqual(needed, set(files), name)
        # The fonts' license goes wherever they go.
        self.assertIn("SIL OPEN FONT LICENSE", files["assets/OFL.txt"].upper())

    def test_every_figure_of_a_server_can_be_hidden(self):
        files = self.build(("2030-01-01-a", [*everything("plex"), *everything("emby", 2.0)], {}))
        page = files["results/2030-01-01-a/index.html"]
        for name in ("plex", "emby"):
            self.assertIn(f"data-toggle='{name}'", page)
            figures = re.findall(rf"<li data-server='{name}' data-figures='([^']+)'", page)
            self.assertGreater(len(figures), 20)
            for figure in figures:
                low, median, high = map(float, figure.split())
                self.assertTrue(low <= median <= high, figure)
        # Each row of bars has one for both servers, so that what is left can be drawn to their scale.
        for chart in re.findall(r"<ul class='bars'>(.*?)</ul>", page, re.S):
            self.assertEqual(re.findall(r"data-server='(\w+)'", chart), ["emby", "plex"])

    def test_the_layout_follows_the_size_of_the_readers_text(self):
        # In px, whoever has larger text in their browser gets a layout that their text has no room in.
        for name in ("style.css", "home.css", "report.css"):
            self.assertEqual(re.findall(r"@(?:media|container)[^{]*\dpx", pages.web(name)), [], name)

    def test_it_is_a_site_without_results_too(self):
        self.assertEqual(self.data(self.build())["results"], [])

    def test_links_name_the_repository_and_the_address(self):
        files = self.build(("2030-01-01-a", list(everything("plex")), {}), url="https://someone.github.io/fork/", repository="someone/fork", branch="main")
        self.assertIn("https://github.com/someone/fork/blob/main/docs/METHODOLOGY.md", files["index.html"])
        for file in ("index.html", "results/2030-01-01-a/index.html"):
            self.assertRegex(files[file], r'property="og:image" content="https://someone\.github\.io/fork/social\.jpg\?[0-9a-f]{8}"')
            self.assertEqual([files[file].count(f'property="og:{name}"') for name in ("title", "description", "url", "image")], [1, 1, 1, 1])
        self.assertIn('content="https://someone.github.io/fork/results/2030-01-01-a/"', files["results/2030-01-01-a/index.html"])

    def test_a_result_cant_put_code_into_it(self):
        code = "</script><script>alert(1)</script><img src=x onerror=alert(1)>"
        servers = {"plex": {"name": code, "type": "plex", "image": code, "digest": code, "notes": [code]}}
        lines = [*everything("plex"), {"server": "plex", "measure": "version", "value": code},
                 {"server": "plex", "measure": "error", "value": None, "detail": {"step": code, "error": code}},
                 {"server": "plex", "measure": "served.hdr", "value": None, "detail": {**FINE, "video": code, "audio": code, "problems": [code]}}]
        words = {name: code for name in ("processor", "architecture", "docker", "system", "host", "commit", "benchmark", "command", "started", "note")}
        files = self.build(("2030-01-01-a", lines, {"servers": servers, **words, "tools": {code: code}}))
        for name in ("index.html", "results/2030-01-01-a/index.html"):
            self.assertNotIn("<script>alert", files[name])
            self.assertNotIn("<img src=x", files[name])
        self.assertEqual(self.data(files)["results"][0]["computer"], code)

    def test_words_where_numbers_belong_are_refused(self):
        said, fine = config.load(), list(everything("plex"))
        for lines, changes in (
            ([{"server": "plex", "measure": "scan.done", "value": "<b>"}], {}),
            ([*fine, {"server": "plex", "measure": "served.direct", "value": None, "detail": {**FINE, "width": "<b>"}}], {}),
            (fine, {"config": said | {"limits": said["limits"] | {"cpus": "<b>"}}}), (fine, {"config": said | {"rounds": "<b>"}}),
            (fine, {"method": "<b>"}), (fine, {"docker_cores": "<b>"}), (fine, {"minutes": "<b>"}),
        ):
            with self.subTest(changes), self.assertRaises(share.ShareError):
                self.build(("2030-01-01-a", lines, changes))

    def test_a_folder_with_something_else_in_it_stays_as_it_is(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(f"{folder}/mine", "w"):
                pass
            with self.assertRaises(share.ShareError):
                site.build(folder)
            self.assertEqual(os.listdir(folder), ["mine"])


if __name__ == "__main__":
    unittest.main()
