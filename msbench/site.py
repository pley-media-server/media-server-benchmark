"""The website of all shared results: ./bench site. GitHub Pages serves it, and it opens from a folder as well."""

import json
import os
import re
import shutil

from . import charts, report
from .measures import measure
from .page import ICON, LOGO, listed, page, palette, text
from .results import Results, figure, size
from .share import RESULTS, ShareError, shared
from .tests import described

HERE = os.path.dirname(os.path.abspath(__file__))
REPOSITORY = "pley-media-server/media-server-benchmark"
SHORT = {
    "scan.done": "Scan", "browse.grid": "Open a library", "posters.first": "Posters", "start.direct": "Play",
    "start.transcode": "Play, converted", "speed.transcode.1": "Convert 1080p", "speed.hdr.1": "Convert 4K HDR",
    "startup.fresh": "Start up", "idle.memory": "Memory at rest", "scan.cpu": "Cost of a scan",
}
"""The figures that the first page can show, by what it calls them."""
FILES = {"results.csv": "CSV", "summary.json": "JSON", "results.jsonl": "Raw data", "environment.json": "How it was run"}
"""What is beside each report, by what its link is called."""
NUMBERS = ("width", "height", "channels", "kbps", "count", "want", "looked_at", "unread", "streams", "others", "beside", "disk")
MARK = ".made-by-bench"
"""A file that says that a folder is a site of ours, which can be made anew."""
ADDRESS = """<script>
if(location.protocol==='file:')for(const kind of ['click','auxclick'])addEventListener(kind,event=>{
const link=event.target.closest('a[href]');if(link&&link.protocol==='file:'&&link.pathname.endsWith('/'))link.pathname+='index.html'},true);
else if(location.pathname.endsWith('/index.html'))history.replaceState(null,'',location.pathname.slice(0,-10)+location.search+location.hash)
</script>"""
"""Links name folders, so that no address ends in index.html. Opened from a disk, a page has to name the file."""


def build(target, results=RESULTS, url="", repository="", branch=""):
    """Writes the site, and gives how many results it has."""
    if os.path.isdir(target) and os.listdir(target) and not os.path.exists(f"{target}/{MARK}"):
        raise ShareError(f"{target} has something else in it. Name a folder that is new or empty")
    shutil.rmtree(target, ignore_errors=True)
    os.makedirs(target)
    open(f"{target}/{MARK}", "w").close()
    repository = repository or os.environ.get("GITHUB_REPOSITORY") or REPOSITORY
    branch = branch or os.environ.get("GITHUB_REF_NAME") or "master"
    url = url.rstrip("/")
    said = [entry(name, f"{results}/{name}", f"{target}/results/{name}", url) for name in shared(results)]
    measures = [{"name": name, "short": short, "title": measure(name).title, "says": measure(name).says, "more": measure(name).more_is_better}
                for name, short in SHORT.items()]
    with open(f"{HERE}/site.html") as file:
        content = file.read()
    shutil.copy(f"{os.path.dirname(HERE)}/docs/images/social.png", f"{target}/social.png")
    for name, value in {
        "address": ADDRESS, "light": palette(0), "dark": palette(1), "icon": ICON, "logo": LOGO, "social": social(url),
        "repository": text(f"https://github.com/{repository}"), "branch": text(branch), "folder": text(repository.split("/")[-1]),
        "data": json.dumps({"results": said, "measures": measures}, ensure_ascii=False).replace("<", "\\u003c"),
    }.items():
        content = content.replace(f"{{{{{name}}}}}", value)
    with open(f"{target}/index.html", "w") as file:
        file.write(content)
    return len(said)


def social(url):
    """The picture that a link to the site has in a chat. It has to be a whole address."""
    return (f'<meta property="og:image" content="{text(url)}/social.png"><meta property="og:url" content="{text(url)}/">'
            '<meta name="twitter:card" content="summary_large_image">') if url else ""


def entry(name, folder, target, url):
    """One result: its page and its files, and what the list says of it."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ShareError(f"results/{name}: a result's folder has small letters, digits and dashes in its name")
    results = Results(folder)
    sound(name, results)
    os.makedirs(target)
    for file in ("environment.json", "results.jsonl"):
        shutil.copy(f"{folder}/{file}", target)
    # Made from the measurements, and not copied: whoever sent a result could have put anything into its page.
    os.remove(report.write(target))
    said, facts = results.environment, results.facts()
    title = f"{', '.join(results.servers.values())} on {said['processor']}"
    made = page(results, "../../", FILES.items()).replace("</title>", "</title>" + ADDRESS + (
        f'<meta property="og:title" content="{text(title)}"><meta property="og:description" content="Media Server Benchmark, {text(said["date"])}">'
        + social(url).replace(f'{text(url)}/">', f'{text(url)}/results/{name}/">') if url else ""), 1)
    with open(f"{target}/index.html", "w") as file:
        file.write(made)
    limits = said["config"]["limits"]
    return {
        "page": f"results/{name}/", "date": said["date"], "computer": said["processor"], "system": said["host"],
        "cores": limits["cpus"], "memory": size(limits["memory"]), "library": facts["Library"].replace(" made", ""),
        "rounds": said["config"]["rounds"], "tests": described(results.tests()), "note": said.get("note", ""),
        "servers": [{"key": key, "name": server, "kind": said["servers"][key]["name"], "type": said["servers"][key]["type"],
                     "version": re.sub(r"-[0-9a-f]{8,}$", "", results.version(key)), "color": charts.place(results, key)} for key, server in results.servers.items()],
        "figures": {name: {key: {"median": results.median(name, key), "shown": figure(results, name, key)[0], "odd": bool(results.odd(name, key)),
                                 "mark": results.mark(name, key)}
                           for key in results.servers if results.median(name, key) is not None}
                    for name in SHORT if name in results.values},
        "footnotes": {name: [f"{mark} {listed(servers)}: {why}." for mark, servers, why in results.footnotes([name])]
                      for name in SHORT if name in results.values},
    }


def sound(name, results):
    """Refuses a result with words where numbers belong, as those end up in the page as they are."""
    def need(condition, what):
        if not condition:
            raise ShareError(f"results/{name}: {what} isn't a number")

    def number(value):
        return value is None or isinstance(value, (int, float))

    said = results.environment
    need(number(said.get("method")) and number(said["docker_cores"]) and number(said["docker_memory"]) and number(said.get("minutes")), "something in environment.json")
    for path, value in (("rounds", said["config"]["rounds"]), ("limits.cpus", said["config"]["limits"]["cpus"]),
                        ("library.videos", said["config"]["library"]["videos"]), ("films.minutes", said["config"]["films"]["minutes"])):
        need(number(value), path)
    for line in results.lines:
        need(number(line["value"]) or line["measure"] == "version", line["measure"])
        detail = line.get("detail") or {}
        need(all(number(detail.get(key)) for key in NUMBERS), f"a detail of {line['measure']}")
        need(all(number(value) for point in detail.get("curve", []) for value in point), "a curve")
