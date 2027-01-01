"""The reports and the shared results."""

import copy
import json
import os
import re
import tempfile
import unittest

from msbench import charts, config, measures, method, report, share, sheet, site, tests
from msbench.page import page
from msbench.player import KINDS
from msbench.results import Results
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
                    **FINE, "problems": ["HDR conversion isn't available"], "frame": "'><script>"}},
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
            self.assertIn("still at work", shown)
            self.assertIn("&lt;script", shown)
            self.assertNotIn("'><script>", shown)
        self.assertIn("no result", page)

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
            (0.0042, "ms", "4.2 ms"), (1.5, "ms", "1,500 ms"), (75, "s", "1 min 15 s"), (7.123, "s", "7.12 s"),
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
        self.assertTrue(waited[0].endswith(": Plex (step 4, step 7)"), waited)
        self.assertEqual(len(found), 4)
        self.assertTrue(found[3].endswith(": Plex (streams)"), found[3])
        self.assertIn("as the run began", found[0])
        self.assertTrue(found[1].endswith(": Plex (scan, idle)"), found[1])
        self.assertTrue(found[2].endswith(": Emby (browse)"), found[2])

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
        self.assertIn("stopped before its end", str(found.problems()))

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
                self.assertIn("Only runs with the same tests can be compared", sheet.sheet(results))
                report.write(folder)

    def test_a_library_of_ones_own_says_who_found_less(self):
        said = copy.deepcopy(config.load())
        said["library"]["movies_folder"] = "(a library of their own)"
        listed = [{"server": server, "measure": "scan.listed", "value": 1, "detail": {"curve": [[0, 0]], "count": count}}
                  for server, count in (("plex", 1000), ("emby", 4000))]
        self.assertIn(("Plex", "it found 1,000 videos, where another found 4,000"), self.rounds(listed, config=said).problems())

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
                self.assertEqual("each with 4 cores" in page, count > 1)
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
    def results(self, **more):
        servers = {key: {"name": key.title(), "type": key, "image": "x", "digest": "y", "notes": []} for key in ("silo", "plex")}
        servers["silo"].update(more)
        lines = [{"server": key, "measure": name, "value": 0.1} for key in servers for name in ("posters.first", "posters.again")]
        with tempfile.TemporaryDirectory() as folder:
            write(folder, lines, servers=servers)
            return Results(folder)

    def test_silos_posters_have_their_note_in_old_results_too(self):
        for more in ({}, {"remarks": dict(SERVERS["silo"].remarks)}):
            said = self.results(**more)
            self.assertEqual((said.mark("posters.first", "silo"), said.mark("posters.first", "plex"), said.mark("posters.again", "silo")), (" *", "", ""))
            note = "* Silo: " + SERVERS["silo"].remarks["posters.first"]
            self.assertEqual(page(said).count(note), 1)
            self.assertIn("\\" + note, sheet.sheet(said))

    def test_a_note_can_be_of_any_server_and_is_text(self):
        self.assertIn("* Silo: a &lt;b&gt;.", page(self.results(remarks={"posters.again": "a <b>"})))

    def test_remarks_are_of_figures_that_there_are(self):
        for kind in SERVERS.values():
            for name in kind.remarks:
                self.assertIn(name, measures.MEASURES)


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

    def test_it_is_a_site_without_results_too(self):
        self.assertEqual(self.data(self.build())["results"], [])

    def test_links_name_the_repository_and_the_address(self):
        files = self.build(("2030-01-01-a", list(everything("plex")), {}), url="https://someone.github.io/fork/", repository="someone/fork", branch="main")
        self.assertIn("https://github.com/someone/fork/blob/main/docs/METHODOLOGY.md", files["index.html"])
        self.assertIn('content="https://someone.github.io/fork/social.png"', files["index.html"])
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
