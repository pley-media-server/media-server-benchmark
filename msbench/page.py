"""The report as one page that needs nothing else: report.html. And what the website's pages have in common with it."""

import base64
import html
import json
import os
import re
import urllib.parse

from . import charts
from . import measures
from .measures import PLAY_NAMES, PLAYS, SECTIONS, measure, shown
from .method import NOT_COVERED, RULES, TESTS
from .player import KINDS
from .results import figure, rate, size

HERE = os.path.dirname(os.path.abspath(__file__))
REPOSITORY, BRANCH = "pley-media-server/media-server-benchmark", "master"
SITE = "https://pley-media-server.github.io/media-server-benchmark/"
text = html.escape


def web(name):
    with open(f"{HERE}/web/{name}") as file:
        return file.read().strip()


with open(f"{os.path.dirname(HERE)}/docs/images/logo.svg") as drawing:
    LOGO = re.sub(r" role=\"img\" aria-label=\"[^\"]*\"", " aria-hidden='true'", drawing.read().strip())
PLEY = "https://pley.media"
PLEYS = ("<svg viewBox='0 0 64 64' aria-hidden='true'><defs><linearGradient id='pley' x1='12' y1='15' x2='34' y2='49' gradientUnits='userSpaceOnUse'><stop stop-color='#bae6fd'/><stop offset='1' stop-color='#38bdf8'/></linearGradient></defs>"
         "<g transform='translate(-16 -16) scale(1.5)'><path fill='#0369a1' d='M46 21.5h3a3 3 0 0 1 3 3v15a3 3 0 0 1-3 3h-3z'/><path fill='#0284c7' d='M36 18.5h4.5a3.5 3.5 0 0 1 3.5 3.5v20a3.5 3.5 0 0 1-3.5 3.5H36z'/>"
         "<path fill='url(#pley)' fill-rule='evenodd' d='M16 15.5h14a4 4 0 0 1 4 4v25a4 4 0 0 1-4 4H16a4 4 0 0 1-4-4v-25a4 4 0 0 1 4-4zM19 27v10a1 1 0 0 0 1.51.86l8.5-5a1 1 0 0 0 0-1.72l-8.5-5A1 1 0 0 0 19 27z'/></g></svg>")
ICON = f"data:image/svg+xml,{urllib.parse.quote(LOGO)}"
FONTS = (("Geist", "geist", "100 900", "normal"), ("Instrument Serif", "instrument-serif-italic", "400", "italic"), ("Geist Mono", "geist-mono", "100 900", "normal"))
CHEVRON = "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='{}'/></svg>"
DOWN, LEFT, RIGHT = (CHEVRON.format(path) for path in ("m6 9 6 6 6-6", "M19 12H5m7-7-7 7 7 7", "M5 12h14m-7-7 7 7-7 7"))
GITHUB = ("<svg viewBox='0 0 24 24' fill='currentColor' aria-hidden='true'><path d='M12 .3a12 12 0 0 0-3.8 23.4c.6.1.8-.3.8-.6v-2c-3.3.7-4-1.6-4-1.6-.6-1.4-1.4-1.8-1.4-1.8-1"
          "-.7.1-.7.1-.7 1.2 0 1.9 1.2 1.9 1.2 1 1.8 2.8 1.3 3.5 1 0-.8.4-1.3.7-1.6-2.7-.3-5.5-1.3-5.5-6 0-1.2.5-2.3 1.3-3.1-.2-.4-.6-1.6 0-3.2 0 0 1-.3 3.4 1.2a11.5 11.5 0 0 1 6 0c2.3-1.5 "
          "3.3-1.2 3.3-1.2.6 1.6.2 2.8 0 3.2.9.8 1.3 1.9 1.3 3.2 0 4.6-2.8 5.6-5.5 5.9.5.4.9 1 .9 2.2v3.3c0 .3.1.7.8.6A12 12 0 0 0 12 .3'/></svg>")
THEME = ("<svg class='sun' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' aria-hidden='true'><circle cx='12' cy='12' r='4'/>"
         "<path d='M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4'/></svg>"
         "<svg class='moon' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linejoin='round' aria-hidden='true'><path d='M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z'/></svg>")
CALLED = {"h264": "H.264", "hevc": "HEVC", "av1": "AV1", "aac": "AAC", "ac3": "AC-3", "eac3": "E-AC-3", "mp3": "MP3"}
SOUND = {1: "mono", 2: "stereo", 6: "5.1"}
"""What people call a stream's codecs and channels."""
FIRST = ("<script>document.documentElement.classList.add('js');"
         "try{if(localStorage.getItem('msb.theme')==='midday')document.documentElement.dataset.theme='midday'}catch{}</script>")
"""Before anything is drawn, so that nothing jumps or changes its color."""


# What every page has

def look(more, assets=""):
    """The style sheet. The site's pages have the typefaces and the sky beside them, in `assets`. A report has them in itself, and
    a plain sky."""
    css = "".join(f"@font-face{{font-family:\"{family}\";font-style:{style};font-weight:{weight};font-display:swap;src:url({source(file, assets)}) format(\"woff2\")}}"
                  for family, file, weight, style in FONTS if assets or file != "geist-mono")
    sky = f".sky{{background:url({assets}sky.webp) top/cover}}" if assets else ""
    return f"<style>{css}{web('style.css')}{web(more)}{sky}:root{{{palette(1)}}}[data-theme=midday]{{{palette(0)}}}</style>"


def source(name, assets):
    if assets:
        return f"{assets}{name}.woff2"
    with open(f"{HERE}/web/{name}.woff2", "rb") as file:
        return f"data:font/woff2;base64,{base64.b64encode(file.read()).decode()}"


def header(home, repository):
    """The bar at the top. A report that somebody has on their disk, which has no `home`, names the website."""
    links = "".join(f"<a href='{text(home)}#{place}'>{name}</a>" for place, name in (("results", "Results"), ("fair", "How it works"))) if home else ""
    return (f"<header class='bar-top'><div class='wide'><a class='brand' href='{text(home or SITE)}'>{LOGO}Media Server Benchmark</a>"
            + (f"<nav aria-label='Main'>{links}</nav>" if home else "")
            + f"<div class='tools'><a class='tool pley' href='{PLEY}' aria-label='Pley'>{PLEYS}<span>Pley</span></a><a class='tool' href='https://github.com/{text(repository)}' target='_blank' rel='noopener' aria-label='GitHub'>{GITHUB}</a>"
            f"<button class='tool theme' type='button' aria-label='Light or dark'>{THEME}</button>"
            + (f"<a class='button other small' href='{text(home)}#run'>Run it yourself</a>" if home else "") + "</div></div></header>")


def footer(home, repository, branch):
    code = f"https://github.com/{text(repository)}"
    return (f"<footer><div class='wide'><a class='brand' href='{text(home or SITE)}'>{LOGO}Media Server Benchmark</a><a href='{code}' target='_blank' rel='noopener'>GitHub</a>"
            f"<a href='{code}/blob/{text(branch)}/docs/METHODOLOGY.md' target='_blank' rel='noopener'>Methodology</a><a href='{code}/blob/{text(branch)}/LICENSE' target='_blank' rel='noopener'>License</a>"
            f"<a href='{code}/issues' target='_blank' rel='noopener'>Report a problem</a><a href='{PLEY}'>Pley</a><p>A framework for benchmarking media servers. Free software under the AGPL-3.0.</p></div></footer>")


def palette(theme):
    """The servers' colors, those of their edges and of a tick on them, as the style sheet has them: 0 for the light theme, 1 for the dark one."""
    return "".join(f"--s{number}:{pair[theme]};--e{number}:{charts.edge(pair[theme])};--t{number}:{'#05070a' if theme or pair[theme] in charts.PALE else '#fff'};" for number, pair in enumerate(charts.COLORS))


# The report

def page(results, home="", files=(), repository=REPOSITORY, branch=BRANCH):
    """The report. On the site, `home` is where the list of all results is, and `files` are those beside it."""
    about_it, servers = results.environment, results.servers
    sections = [
        ("overview", "Overview", overview(results)),
        *((section.lower(), section, part(results, section)) for section in SECTIONS if results.names(section)),
        ("streams", "What was sent", sent(results)), ("servers", "About the servers", about(results)), ("run", "About this run", run(results)),
        ("methodology", "Methodology", method(results, repository, branch)),
    ]
    sections = [(name, title, body) for name, title, body in sections if body]
    content = "".join(f"<section class='part' id='{name}'><h2>{title}</h2>{body}</section>" for name, title, body in sections)
    names = max(4.5, min(9, .5 * max(map(len, servers.values())) + 1))
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{text(listed(servers.values()))}: Media Server Benchmark</title><link rel='icon' href='{ICON}'>{FIRST}{look('report.css', f'{home}assets/' if home else '')}</head>"
            f"<body style='--names:{names}rem'>{header(home, repository)}<main>{top(results, home, files)}<div class='wide split'>{rail(results, sections)}<div>{content}</div></div></main>"
            f"{footer(home, repository, branch)}<script>{web('base.js')}{web('report.js')}</script></body></html>")


def top(results, home, files):
    about_it, servers = results.environment, results.servers
    limits, rounds = about_it["config"]["limits"], about_it["config"]["rounds"]
    each = f"{text(str(limits['cpus']))} processor cores and {text(size(limits['memory']))} of memory"
    facts = {
        "Processor": about_it["processor"], "Library": results.facts()["Library"].replace(" generated", ""), "Rounds": str(rounds),
        "For each server": f"{limits['cpus']} cores, {size(limits['memory'])}", "Duration": shown(about_it["minutes"] * 60, "s").removesuffix(" 0 s") if about_it.get("minutes") else "",
    }
    return (
        "<div class='top low'><div class='sky' aria-hidden='true'></div><div class='wide title'>"
        + (f"<a class='back' href='{text(home)}#results'>{LEFT}All results</a>" if home else "")
        + f"<h1>{text(listed(servers.values()))}{' <em>side by side</em>' if len(servers) > 1 else ''}</h1>"
        f"<p class='lede'>Measured on {text(day(about_it['date']))}. "
        + (f"All servers ran on the same computer, one at a time, each with {each}." if len(servers) > 1 else f"It ran with {each}.") + "</p>"
        + "<dl class='facts card'>" + "".join(f"<div><dt>{name}</dt><dd>{text(value)}</dd></div>" for name, value in facts.items() if value) + "</dl>"
        f"<div class='ran'><code>{text(results.facts()['Command'])}</code><span>Benchmark {text(results.benchmark())}</span>"
        + ("<span class='files'>" + "".join(f"<a class='link' href='{text(name)}'>{text(says)}</a>" for name, says in files) + "</span>" if files else "")
        + "</div></div></div>")


def rail(results, sections):
    """Which servers are shown, and where the reader is."""
    return ("<aside class='rail'><label class='jump'><select aria-label='Go to a section'>" + "".join(f"<option>{title}</option>" for _, title, _ in sections)
            + "</select></label><div class='filter'><p class='label'><span>Show servers</span><button type='button' class='all' hidden>Show all</button></p>"
            "<div class='chips' role='group' aria-label='Servers to show'>" + "".join(
                f"<button type='button' class='chip' aria-pressed='true' data-toggle='{text(key)}'>{dot(results, key)}{text(name)}<small>{text(short(results.version(key)))}</small></button>"
                for key, name in results.servers.items())
            + "</div></div><nav aria-label='On this page'>" + "".join(f"<a href='#{name}'>{title}</a>" for name, title, _ in sections) + "</nav></aside>")


def short(version):
    """A version without the code of its commit."""
    return re.sub(r"-[0-9a-f]{8,}$", "", version)


def day(date):
    """ "2027-01-01" as people write it."""
    found = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", date)
    if not found or not 1 <= int(found[2]) <= 12:
        return date
    months = "January February March April May June July August September October November December".split()
    return f"{months[int(found[2]) - 1]} {int(found[3])}, {found[1]}"


def listed(words):
    words = list(words)
    return " and ".join(filter(None, (", ".join(words[:-1]), words[-1])))


def paint(results, key):
    return f"background-color:var(--s{charts.place(results, key)});box-shadow:inset 0 0 0 1px var(--e{charts.place(results, key)})"


def dot(results, key):
    return f"<i class='dot' style='{paint(results, key)};--tick:var(--t{charts.place(results, key)})'></i>"


def marked(results, name, key):
    return f"<span class='mark'>{mark}</span>" if (mark := results.mark(name, key).strip()) else ""


def better(what):
    return f"<span class='together'>{said}</span>" if (said := measures.better(what)) else ""


# Its parts

def overview(results):
    """One or two figures from each area, in one table with a small bar under each."""
    names = results.headline()
    if not names:
        return ""
    rows = []
    for name in names:
        what, cells = measure(name), ""
        full, most = scale(results, name)
        best = places(results, name)
        for key in results.servers:
            median = results.median(name, key)
            if median is None:
                cells += f"<td data-server='{text(key)}' data-name='{text(results.servers[key])}' class='none'><b>No result</b></td>"
                continue
            cells += (f"<td data-server='{text(key)}' data-name='{text(results.servers[key])}' data-figures='{median} {median} {median}' style='--at:{median / most:.4f}'{placed(best.get(key))}>"
                      f"<b>{figure(results, name, key)[0]}{marked(results, name, key)}</b><span class='mini'><i style='{paint(results, key)}'></i></span>"
                      + (f"<small>{took}</small>" if (took := rate(results, name, key)) else "") + "</td>")
        rows.append(f"<tr data-chart{full}><th scope='row'>{text(what.title)}<small>{better(what)}</small></th>{cells}</tr>")
    once = results.environment["config"]["rounds"] == 1
    return (f"<p class='lede'>A few numbers from every area, {'measured in a single round, so only large differences mean something' if once else 'each the median of all rounds'}. "
            "The sections below have the rest.</p><div class='cards'><div class='card full over'><table><thead><tr><th></th>"
            + "".join(f"<th scope='col' data-server='{text(key)}'>{text(name)}</th>" for key, name in results.servers.items())
            + f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div></div>{said(results, results.footnotes(names))}{key_to(results)}")


def places(results, name):
    """How good each server's figure is beside the others, 0 for the best, as the page shades that one. Figures that read the same share a place.
    One that can't be compared has none, and nobody has where neither direction is better or all are the same."""
    more = measure(name).more_is_better
    fit = [key for key in results.servers if results.median(name, key) is not None and not results.odd(name, key)]
    order = list(dict.fromkeys(figure(results, name, key)[0] for key in sorted(fit, key=lambda key: results.median(name, key), reverse=bool(more))))
    return {key: order.index(figure(results, name, key)[0]) for key in fit} if more is not None and len(order) > 1 else {}


def placed(place):
    return "" if place is None else f" data-place='{place}'" + (" class='best'" if place == 0 else "")


def key_to(results):
    """What the marks in the charts are."""
    figures = [(name, key) for name in results.values for key in results.servers if results.median(name, key) is not None]
    marks = [f"<li>{sign}{text(says)}</li>" for sign, says, used in (
        ("<i class='sign'></i>", "From the lowest to the highest result", any(results.spread(*one) for one in figures)),
        ("<i class='sign odd'></i>", "† Other work than the rest did, so don't compare it", any(results.odd(*one) for one in figures)),
        ("", "* Read its note below", any("*" in results.mark(*one) for one in figures))) if used]
    if any(places(results, name) for name in results.headline()):
        marks.insert(0, "<li><i class='sign best'></i>Best result in a table's row. A small difference can be chance</li>")
    return f"<div class='key'><h3>In the charts and tables</h3><ul>{''.join(marks)}</ul></div>" if marks else ""


def said(results, footnotes):
    """What the marks of figures mean."""
    return "".join(f"<p class='foot' data-servers='{text(' '.join(keys))}'>{mark} {text(listed(results.servers[key] for key in keys))}: {text(why)}.</p>"
                   for mark, keys, why in footnotes)


def scale(results, name):
    """What the longest bar stands for. VMAF's 100 is the original itself."""
    return (" data-full='100'", 100) if measure(name).unit == "VMAF" else ("", results.most(name) or 1)


def views(results, section):
    """What the section shows: {what one can pick: (a line about it, its measures)}, and below that {title: measures}."""
    names = results.names(section)
    counts = sorted({int(name.split(".")[-1]) for name in names if name.startswith(("speed.", "cost."))})
    many = {count: f"{count} stream{'s' if count > 1 else ''}" for count in counts}
    used = {play: [name for name in names if re.fullmatch(rf"(memory|cores)\.{play}\.{first}", name)]
            for play in PLAY_NAMES if (first := min((int(name.split(".")[-1]) for name in names if name.startswith(f"memory.{play}.")), default=0))}
    picks, below = {
        "Startup": ({}, {"": ["startup.fresh", "startup.again", "startup.library", "startup.plays"]}),
        "Library": ({}, {"": ["scan.done", "scan.quiet", "rescan.done", "add.read", "scan.cpu", "rescan.cpu"]}),
        "Browsing": ({
            "One person": ("One page at a time, while the server does nothing else.",
                           ["browse.home", "browse.grid", "browse.detail", "browse.episodes", "browse.search", "browse.grid_deep", "posters.first", "posters.again"]),
            "While transcoding": ("One page at a time, while the server transcodes two movies.", ["busy.grid", "busy.detail"]),
            "Many at once": ("Many connections that all ask for pages without a break.", ["load.grid", "load.detail", "load.cpu.grid", "load.cpu.detail"]),
        }, {}),
        "Playback": ({title: (KINDS[play].says, [f"{what}.{play}" for what in PLAYS]) for play, title in PLAY_NAMES.items()}, {}),
        "Streaming": ({"Original file": (KINDS["direct"].says, ["direct.rate", "direct.cpu"]),
                       **{f"Sound converted, {many[count]}": (KINDS["remux"].says, [f"speed.remux.{count}", f"cost.remux.{count}"]) for count in counts}}, {}),
        "Transcoding": ({many[count].capitalize(): (f"{many[count].capitalize()} at the same time." if count > 1 else "One stream, with the processor to itself.", [
            f"{what}.{play}.{count}" for what in ("speed", "cost") for play in ("transcode", "hdr")]) for count in counts},
            {"Picture quality": ["quality.transcode", "quality.low"]}),
        "Resources": ({
            "At rest": ("While nobody uses the server.", ["idle.memory", "idle.cpu"]),
            "Scan": ("The first scan of the library.", ["scan.memory", "use.cores.scan"]),
            "Browsing": ("Many connections that all ask for lists of movies.", ["use.memory.grid", "use.cores.grid"]),
            "Original file": ("Several viewers download a movie as it is.", ["use.memory.direct", "use.cores.direct"]),
            **{{"remux": "Sound converted", "transcode": "1080p", "hdr": "4K HDR"}[play]: (KINDS[play].says, its) for play, its in used.items()},
        }, {"On disk": ["disk.data", "disk.image", "scan.read", "scan.written"]}),
    }[section]
    return ({pick: (says, its) for pick, (says, wanted) in picks.items() if (its := [name for name in wanted if name in names])},
            {title: its for title, wanted in below.items() if (its := [name for name in wanted if name in names])})


def part(results, section):
    """A section: its charts, all its numbers, and how they were measured."""
    picks, below = views(results, section)
    out = f"<p class='lede'>{text(SECTIONS[section])}</p>"
    if section == "Library":
        out += curve(results)
    if picks:
        name = section.lower()
        out += f"<div class='tabs' role='tablist' aria-label='{section}'>" + "".join(
            f"<button type='button' role='tab' id='{name}-tab-{number}' aria-controls='{name}-{number}' aria-selected='{'false' if number else 'true'}' tabindex='{-1 if number else 0}'>{text(pick)}</button>"
            for number, pick in enumerate(picks)) + "</div>"
        for number, (pick, (says, names)) in enumerate(picks.items()):
            out += (f"<div class='panel{'' if number else ' on'}' role='tabpanel' id='{name}-{number}' aria-labelledby='{name}-tab-{number}' data-name='{text(pick)}'>"
                    f"<p class='about'>{text(says)}</p>{cards(results, names, True)}</div>")
    for title, names in below.items():
        out += (f"<h3 class='sub'>{title}</h3>" if title else "") + cards(results, names)
    if section == "Transcoding":
        out += frames(results)
    return out + f"<div class='more'>{numbers(results, section)}{explained(section)}</div>"


def cards(results, names, brief=False):
    """Their charts. What has to be said of one stands in it, and what has to be said of several once below them."""
    several = [note for note in results.footnotes(names) if sum(note[2] in [why for *_, why in results.footnotes([name])] for name in names) > 1]
    return (f"<div class='cards'>{''.join(card(results, name, brief, [note[2] for note in several]) for name in names)}</div>"
            + (f"<div class='below'>{said(results, several)}</div>" if several else ""))


def card(results, name, brief=False, elsewhere=()):
    """A bar for each server: its median, and how far its figures were apart. One that can't be compared is striped."""
    what, (full, most) = measure(name), scale(results, name)
    rows = []
    for key, server in results.servers.items():
        median, spread = results.median(name, key), results.spread(name, key)
        head = f"<span class='name' title='{text(server)}'>{text(server)}</span>"
        if median is None:
            rows.append(f"<li data-server='{text(key)}'>{head}<span class='none'>No result</span></li>")
            continue
        low, high = spread[:2] if spread else (median, median)
        value, apart = figure(results, name, key)
        rows.append(
            f"<li data-server='{text(key)}' data-figures='{low} {median} {high}' style='--low:{low / most:.4f};--at:{median / most:.4f};--high:{high / most:.4f}'>{head}"
            f"<span class='plot'><i class='bar{' odd' if results.odd(name, key) else ''}' style='{paint(results, key)}'></i>{'<i class=range></i>' if spread else ''}"
            f"<b>{value}{marked(results, name, key)}{f' <small>{took}</small>' if (took := rate(results, name, key)) else ''}</b></span>"
            + (f"<span class='tip'>Lowest to highest: {apart}, {spread[2]} tries</span>" if apart else "") + "</li>")
    return (f"<section class='card{' rated' if name == 'quality.transcode' else ''}' data-chart{full}><h3>{text(what.short if brief and what.short else what.title)}</h3><p>{text(what.says)} {better(what)}</p>"
            f"<ul class='bars'>{''.join(rows)}</ul>{said(results, [note for note in results.footnotes([name]) if note[2] not in elsewhere])}</section>")


def curve(results):
    """How the library fills. The script draws it again for the width that there is and the servers that are on."""
    drawn = charts.titles(results, lambda key: f"var(--e{charts.place(results, key)})")
    if not drawn:
        return ""
    body, height, _, lines = drawn
    most = max(points[-1][1] for points in lines.values())
    # A server can take its first list back, and then make the whole one.
    falls = [key for key, points in lines.items() if any(after[1] < before[1] for before, after in zip(points, points[1:]))]
    legend = "".join(f"<button type='button' class='chip' aria-pressed='true' data-toggle='{text(key)}'>{dot(results, key)}{text(results.servers[key])} <small>{shown(points[-1][0], 's')}{' *' if key in falls else ''}</small></button>"
                     for key, points in lines.items())
    note = (f"<p class='foot' data-servers='{text(' '.join(falls))}'>* {text(listed(results.servers[key] for key in falls))}: the number of titles it gives falls for a moment "
            "before the scan is done. That's what the server said, and not an error in the chart.</p>") if falls else ""
    data = json.dumps([{"key": key, "name": results.servers[key], "color": charts.place(results, key), "points": points} for key, points in lines.items()]).replace("<", "\\u003c")
    return (f"<div class='cards'><section class='card full'><h3>Titles listed during the scan</h3><p>How many of the {round(most):,} videos each server had listed in the first round, and when all of them were."
            f"{' Turn off a slow server here to see the others up close.' if len(lines) > 1 else ''}</p><div class='legend chips' role='group' aria-label='Servers to show'>{legend}</div><div class='curve'>"
            f"<svg viewBox='0 0 {charts.WIDE} {height}' role='img' aria-label='Titles listed during the scan'>{body}</svg><output id='tip'></output></div>{note}</section></div>"
            f"<script type='application/json' id='curve-data'>{data}</script>")


def numbers(results, section):
    """All of a section's figures as a table, for those who would rather read than look."""
    rows = ""
    names = results.names(section)
    for name in names:
        cells, best = "", places(results, name)
        for key in results.servers:
            value, apart = figure(results, name, key)
            cells += (f"<td data-server='{text(key)}' data-name='{text(results.servers[key])}'{placed(best.get(key))}><b>{value}{marked(results, name, key)}</b>"
                      + "".join(f"<small>{line}</small>" for line in (rate(results, name, key), apart) if line) + "</td>")
        rows += f"<tr><th scope='row'>{text(measure(name).title)}</th>{cells}</tr>"
    return (f"<details><summary>All numbers{DOWN}</summary><div class='inside'><div class='scroll'><table class='numbers'><thead><tr><th></th>"
            + "".join(f"<th scope='col' data-server='{text(key)}'>{text(name)}</th>" for key, name in results.servers.items())
            + f"</tr></thead><tbody>{rows}</tbody></table></div>"
            + ("<p class='foot'>The median, with the lowest and highest result.</p>" if any(results.spread(name, key) for name in names for key in results.servers) else "")
            + ("<p class='foot'>The best result of a row is shaded. If it has a *, read its note too. A small difference can be chance.</p>" if any(places(results, name) for name in names) else "")
            + f"{said(results, results.footnotes(names))}</div></details>")


def explained(section):
    said = TESTS[section]
    return (f"<details><summary>How it's measured{DOWN}</summary><div class='inside prose'>" + "".join(f"<p>{text(line)}</p>" for line in said["how"])
            + "<h3>Keep in mind</h3><ul>" + "".join(f"<li>{text(line)}</li>" for line in said["caveats"]) + "</ul></div></details>")


def frames(results):
    pictures = []
    for key, server in results.servers.items():
        for one in results.details("served.hdr", key)[:1]:
            if re.fullmatch(r"[A-Za-z0-9+/=]+", one.get("frame", "")):
                pictures.append(f"<figure data-server='{text(key)}'><img alt='' src='data:image/jpeg;base64,{one['frame']}'><figcaption>{text(server)}{marked(results, 'start.hdr', key)}</figcaption></figure>")
    return ("<h3 class='sub'>One frame of the 4K HDR movie</h3><p>As each server sent it, to be shown on a normal screen. Servers convert HDR colors in their own ways, so "
            f"the colors can differ.</p><div class='frames'>{''.join(pictures)}</div>"
            + said(results, [(mark, keys, why) for mark, keys, why in results.footnotes(["start.hdr"]) if mark == "†"])) if pictures else ""


def sent(results):
    """What each server really sent, as it was looked at."""
    rows = ""
    for play, title in PLAY_NAMES.items():
        its = ""
        for key, server in results.servers.items():
            if one := results.sent(play, key):
                rate = f"{one['kbps'] / 1000:.1f} Mbit/s" if one.get("kbps") else "Same as the file"
                wrong = text("; ".join(one["problems"]))
                its += (f"<tr data-server='{text(key)}'><th scope='row'>{text(server)}</th><td>{one['width']} × {one['height']}</td><td>{text(CALLED.get(one['video'], one['video']))}</td>"
                        f"<td>{text(CALLED.get(one['audio'], one['audio']))}, {SOUND.get(one['channels']) or str(one['channels']) + ' channels'}</td><td>{rate}</td><td{'' if wrong else ' class=ok'}>{wrong or 'As requested'}</td></tr>")
        rows += f"<tr class='group'><th colspan='6'>{title}</th></tr>{its}" if its else ""
    return ("<p class='lede'>Every stream was saved and checked, as a server that sends less has less to do. Its bitrate is only listed.</p><div class='card pad'><table class='plain'><thead><tr>"
            "<th>Server</th><th>Picture</th><th>Video</th><th>Sound</th><th>Bitrate</th><th>Result</th></tr></thead><tbody>" + rows + "</tbody></table></div>") if rows else ""


def about(results):
    """Each server's version, and what to know about how it was set up."""
    out = ""
    for (key, server), (_, version, image, digest) in zip(results.servers.items(), results.versions()):
        said = "".join(f"<li>{text(note)}</li>" for note in results.words(key, "notes", ()))
        out += (f"<article class='who' data-server='{text(key)}'><div><h3>{dot(results, key)}{text(server)}</h3><p>{text(version)}</p></div>"
                f"<div><ul class='dots'>{said}</ul><code>{text(image)}<br>{text(digest)}</code></div></article>")
    return f"<p class='lede'>What was changed for each one, and what it does differently. The image and its digest get you the exact same version.</p>{out}"


def run(results):
    found = "".join(f"<li><strong>{text(who)}</strong>: {text(what)}.</li>" for who, what in results.problems())
    facts = results.facts() | ({"Note": results.environment["note"]} if results.environment.get("note") else {})
    return ("<div class='card pad'><table><tbody>" + "".join(f"<tr><th scope='row'>{name}</th><td>{text(value[:1].upper() + value[1:])}</td></tr>" for name, value in facts.items())
            + "</tbody></table></div>" + (f"<h3 class='sub'>What to know about this run</h3><div class='inside prose'><ul>{found}</ul></div>" if found else ""))


def method(results, repository, branch):
    return (
        "<p class='lede'>What is the same for every server.</p><dl class='rules'>" + "".join(f"<div><dt>{text(title)}</dt><dd>{text(says)}</dd></div>" for title, says in RULES) + "</dl>"
        "<h3 class='sub'>What isn't measured</h3><div class='inside prose'><ul>" + "".join(f"<li>{text(line)}</li>" for line in NOT_COVERED) + "</ul></div>"
        f"<div class='more'><details><summary>All settings{DOWN}</summary><div class='inside'><pre>{text(json.dumps(results.environment['config'], indent=2))}</pre></div></details></div>"
        f"<p class='foot'>This report uses method {results.environment.get('method', 1)}. <a class='link' href='https://github.com/{text(repository)}/blob/{text(branch)}/docs/METHODOLOGY.md' target='_blank' rel='noopener'>"
        "Read the full methodology</a></p>")
