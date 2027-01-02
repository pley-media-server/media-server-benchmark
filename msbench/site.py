"""The website of all shared results: ./bench site. GitHub Pages serves it, and it opens from a folder as well."""

import hashlib
import json
import os
import re
import shutil

from . import charts, page as pages, report
from .measures import better, measure
from .page import BRANCH, FIRST, HERE, ICON, REPOSITORY, RIGHT, day, listed, look, page, short as brief, text, web
from .results import Results, figure, rate, size
from .share import RESULTS, ShareError, shared
from .tests import described

SHORT = {
    "scan.done": "Library scan", "add.read": "New movies", "browse.grid": "Opening a library", "browse.detail": "Opening a movie",
    "posters.first": "Posters", "start.direct": "Starting a movie", "buffer.transcode": "Starting a transcode", "speed.remux.1": "Converting sound",
    "speed.transcode.1": "1080p transcoding", "quality.transcode": "Picture quality", "speed.hdr.1": "4K HDR transcoding",
    "startup.library": "Restarting", "idle.memory": "Memory at rest",
}
"""The figures that the first page can show, by what it calls them."""
FILES = {"results.csv": "CSV", "summary.json": "JSON", "results.jsonl": "Raw data", "environment.json": "Settings"}
"""What is beside each report, by what its link is called."""
ASSETS = ("geist.woff2", "geist-mono.woff2", "instrument-serif-italic.woff2", "OFL.txt", "sky.webp")
"""What the pages have beside them, from the folder web."""
SOCIAL = f"{os.path.dirname(HERE)}/docs/images/social.jpg"
"""The picture that a link to the site has in a chat."""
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
    branch = branch or os.environ.get("GITHUB_REF_NAME") or BRANCH
    url = url.rstrip("/")
    said = [entry(name, f"{results}/{name}", f"{target}/results/{name}", url, repository, branch) for name in shared(results)]
    # Of one day, the last one first.
    said.sort(key=lambda result: (result["date"], result.pop("started")), reverse=True)
    measures = [{"name": name, "short": short, "title": measure(name).title, "says": measure(name).says, "better": better(measure(name)),
                 "full": 100 if measure(name).unit == "VMAF" else 0}
                for name, short in SHORT.items()]
    content = web("home.html")
    os.makedirs(f"{target}/assets")
    for name in ASSETS:
        shutil.copy(f"{HERE}/web/{name}", f"{target}/assets")
    shutil.copy(SOCIAL, f"{target}/social.jpg")
    for name, value in {
        "address": ADDRESS, "icon": ICON, "first": FIRST, "look": look("home.css", "assets/"), "social": social(url, "How fast is your media server?", "Emby, Jellyfin, Plex, Pley and Silo compared"), "right": RIGHT,
        "header": pages.header("./", repository), "footer": pages.footer("./", repository, branch), "script": web("base.js") + web("home.js"),
        "repository": text(f"https://github.com/{repository}"), "branch": text(branch), "folder": text(repository.split("/")[-1]),
        "links": "".join(f"<li><a class='link' href='{text(result['page'])}'>{text(result['computer'])}, {text(result['date'])}, {text(result['library'])}</a></li>" for result in said),
        "data": json.dumps({"results": said, "measures": measures}, ensure_ascii=False).replace("<", "\\u003c"),
    }.items():
        content = content.replace(f"{{{{{name}}}}}", value)
    with open(f"{target}/index.html", "w") as file:
        file.write(content)
    return len(said)


def social(url, title, says, path=""):
    """What a link to a page looks like in a chat. The picture has to be a whole address, and has a new one when it changes, as chats keep the old."""
    said = {"og:type": "website", "og:site_name": "Media Server Benchmark", "og:title": title, "og:description": says}
    if url:
        with open(SOCIAL, "rb") as file:
            picture = f"{url}/social.jpg?{hashlib.sha256(file.read()).hexdigest()[:8]}"
        said |= {"og:url": f"{url}/{path}", "og:image": picture, "og:image:type": "image/jpeg", "og:image:width": "1200", "og:image:height": "630",
                 "og:image:alt": "How fast is your media server? Emby, Jellyfin, Plex, Pley and Silo compared"}
    return "".join(f'<meta property="{name}" content="{text(value)}">' for name, value in said.items()) + (
        '<meta name="twitter:card" content="summary_large_image">' if url else "")


def entry(name, folder, target, url, repository, branch):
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
    library, rounds = facts["Library"].replace(" generated", ""), said["config"]["rounds"]
    title = listed(results.servers.values()) + (" compared" if len(results.servers) > 1 else "")
    about = f"{said['processor']}, {library}, {rounds} {'round' if rounds == 1 else 'rounds'}. {day(said['date'])}"
    made = page(results, "../../", FILES.items(), repository, branch).replace("</title>", "</title>" + ADDRESS + (
        f'<meta name="description" content="{text(title)}: {text(about)}">' + social(url, title, about, f"results/{name}/")), 1)
    with open(f"{target}/index.html", "w") as file:
        file.write(made)
    limits = said["config"]["limits"]
    return {
        "page": f"results/{name}/", "date": said["date"], "started": str(said.get("started", "")), "computer": said["processor"], "system": said["host"],
        "cores": limits["cpus"], "memory": size(limits["memory"]), "library": library,
        "rounds": rounds, "tests": described(results.tests()), "note": said.get("note", ""),
        "servers": [{"key": key, "name": server, "kind": said["servers"][key]["name"], "type": said["servers"][key]["type"],
                     "version": brief(results.version(key)), "color": charts.place(results, key)} for key, server in results.servers.items()],
        "figures": {name: {key: bar(results, name, key) for key in results.servers if results.median(name, key) is not None}
                    for name in SHORT if name in results.values},
        "footnotes": {name: [{"servers": keys, "says": f"{mark} {listed(results.servers[key] for key in keys)}: {why}."} for mark, keys, why in results.footnotes([name])]
                      for name in SHORT if name in results.values},
    }


def bar(results, name, key):
    """A figure as the first page draws it."""
    median, spread, (value, apart) = results.median(name, key), results.spread(name, key), figure(results, name, key)
    low, high = spread[:2] if spread else (median, median)
    return {"median": median, "low": low, "high": high, "shown": value, "apart": apart, "rate": rate(results, name, key), "odd": bool(results.odd(name, key)), "mark": results.mark(name, key).strip()}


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
