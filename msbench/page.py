"""The report as one page that needs nothing else: report.html."""

import html
import json
import os
import re
import urllib.parse

from . import charts
from .measures import PLAY_NAMES, SECTIONS, measure, shown
from .method import NOT_COVERED, RULES, TESTS
from .results import figure, size

text = html.escape
with open(f"{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/docs/images/logo.svg") as drawing:
    LOGO = drawing.read().strip()
ICON = f"data:image/svg+xml,{urllib.parse.quote(LOGO)}"


def page(results, home="", files=()):
    """The report. On the site, `home` is where the list of all results is, and `files` are those beside it."""
    said, servers = results.environment, results.servers
    limits, rounds = said["config"]["limits"], said["config"]["rounds"]
    light, dark = palette(0), palette(1)
    sections = [section for section in SECTIONS if results.names(section)]
    top = (
        "<header><div class='in'>"
        + (f"<a class='brand' href='{text(home)}'>{LOGO}Media Server Benchmark</a>" if home else f"<p class='brand'>{LOGO}Media Server Benchmark</p>")
        + (f"<p class='ways'><a href='{text(home)}#results'>← All results</a>"
           + "".join(f"<a href='{text(name)}'>{text(says)}</a>" for name, says in files) + "</p>" if home else "")
        + f"<h1>{text(listed(servers.values()))}</h1><p class='lead'>{'On the same computer, each' if len(servers) > 1 else 'Measured'} with "
        f"{text(str(limits['cpus']))} cores and {text(size(limits['memory']))} of memory, in {rounds} round{'s' if rounds != 1 else ''}. "
        f"{text(said['processor'])}, {text(said['date'])}.</p>"
        f"<p class='ran'><code>{text(results.facts()['Command'])}</code><span>{text(results.facts()['Benchmark'])}</span></p>"
        "</div></header><nav><div class='in'>"
        + "".join(f"<a href='#{name.lower().split()[-1]}'>{name}</a>" for name in ("At a glance", *sections))
        + "<a href='#figures'>Every figure</a><a href='#method'>How it was measured</a></div></nav>")
    body = [
        "<p class='servers'>" + "".join(f"<span>{dot(results, key)}{text(name)} <small>{text(results.version(key))}</small></span>"
                                        for key, name in servers.items()) + "</p>",
        "<h2 id='glance'>At a glance</h2>" + cards(results, results.headline()) if results.headline() else "",
        curve(results),
    ]
    for section, says in SECTIONS.items():
        names = results.names(section)
        if names:
            body.append(f"<h2 id='{section.lower()}'>{section}</h2><p>{text(says)}</p>{caveats(section)}{cards(results, names)}")
            if section == "Transcoding":
                body.append(frames(results))
    body += [sent(results), every_figure(results), versions(results), method(results)]
    return (f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<title>Media Server Benchmark, {text(said['date'])}</title><link rel='icon' href='{ICON}'>"
            f"<style>:root{{{light}}}@media(prefers-color-scheme:dark){{:root{{{dark}}}}}{STYLE}</style>"
            f"{top}<main>{''.join(body)}</main><script>{SCRIPT}</script></html>")


def listed(words):
    words = list(words)
    return " and ".join(filter(None, (", ".join(words[:-1]), words[-1])))


def palette(theme):
    """The servers' colors and those of their edges, as the style sheet has them."""
    return "".join(f"--s{number}:{pair[theme]};--e{number}:{charts.edge(pair[theme])};" for number, pair in enumerate(charts.COLORS))


def paint(results, key):
    return f"background-color:var(--s{charts.place(results, key)});box-shadow:inset 0 0 0 1px var(--e{charts.place(results, key)})"


def dot(results, key):
    return f"<i style='{paint(results, key)}'></i>"


def cards(results, names):
    """A card for each measure. Those that were taken for 1, 2 and 4 streams share one."""
    done, out = set(), []
    for name in names:
        family = re.sub(r"\.\d+$", "", name)
        if family not in done:
            done.add(family)
            out.append(card(results, [other for other in names if re.sub(r"\.\d+$", "", other) == family]))
    return f"<div class='cards'>{''.join(out)}</div>"


def card(results, names):
    """A bar for each server: its median, and how far its figures were apart. One that can't be compared is hatched."""
    what, several = measure(names[0]), len(names) > 1
    every = [(results.median(name, key), results.spread(name, key)) for name in names for key in results.servers]
    highest = max([spread[1] if spread else median for median, spread in every if median is not None], default=0) or 1
    rows, odd_ones = [], {}
    for key, server in results.servers.items():
        for number, name in enumerate(names):
            median, spread = results.median(name, key), results.spread(name, key)
            head = f"<th>{text(server)}" if not number else "<th>"
            count = f"<small class='count'>{name.split('.')[-1]}</small>" if several else ""
            if median is None:
                rows.append(f"<tr>{head}<td>{count}<td class='none'>no result")
                continue
            odd = results.odd(name, key)
            if odd:
                odd_ones[server] = odd
            whisker = (f"<u style='left:{spread[0] / highest * 100:.1f}%;width:{(spread[1] - spread[0]) / highest * 100:.1f}%'></u>"
                       if spread else "")
            value, apart = figure(results, name, key)
            rows.append(
                f"<tr>{head}<td>{count}<div class='bar'><div class='{'odd' if odd else ''}' style='width:"
                f"{max(0.5, median / highest * 100):.1f}%;{paint(results, key)}'></div>{whisker}</div>"
                f"<td><b>{value}</b>{' †' if odd else ''}" + (f"<small>{apart}{f', {spread[2]} times' if spread else ''}</small>" if apart else ""))
    title = re.sub(r", \d+ streams?", "", what.title) if several else what.title
    better = "More is better." if what.more_is_better else "Less is better."
    counts = f" For {listed(name.split('.')[-1] for name in names)} streams at once." if several else ""
    foot = "".join(f"<p class='foot'>† {text(listed(server for server, its in odd_ones.items() if its == odd))}: {text(odd)}.</p>"
                   for odd in dict.fromkeys(odd_ones.values()))
    return (f"<section class='card{' several' if several else ''}'><h3>{text(title)}</h3><p>{text(what.says)}{counts} {better}</p>"
            f"<table>{''.join(rows)}</table>{foot}</section>")


def curve(results):
    drawn = charts.titles(results, lambda key: f"var(--e{charts.place(results, key)})")
    if not drawn:
        return ""
    body, height, frame, lines = drawn
    legend = "".join(f"<span>{dot(results, key)}{text(results.servers[key])} <small>{shown(points[-1][0], 's')}</small></span>"
                     for key, points in lines.items())
    most = max(points[-1][1] for points in lines.values())
    data = json.dumps({results.servers[key]: points for key, points in lines.items()}).replace("<", "\\u003c")
    return (
        f"<h2>Titles listed during the scan</h2><p>What each server says it has, {round(most):,} videos in all. First round.</p>"
        f"<p class='servers'>{legend}</p><div class='chart'><svg viewBox='0 0 {charts.WIDE} {height}' role='img' "
        f"aria-label='Titles listed during the scan' id='curve' data-end='{frame['end']}' data-left='{frame['left']}' "
        f"data-right='{frame['right']}'>{body}<line id='cursor' y1='{frame['top']}' y2='{height - frame['bottom']}' "
        f"visibility='hidden'/></svg><output id='tip'></output></div><script type='application/json' id='curve-data'>{data}</script>")


def problems(results):
    found = "".join(f"<li><b>{text(who)}</b>: {text(what)}." for who, what in results.problems())
    return f"<h3>In this run</h3><ul>{found}</ul>" if found else ""


def caveats(section):
    test = TESTS.get(section)
    if not test:
        return ""
    return ("<details><summary>How this is measured, and what to watch for</summary>"
            + "".join(f"<p>{text(line)}</p>" for line in test["how"])
            + "<ul>" + "".join(f"<li>{text(line)}" for line in test["caveats"]) + "</ul></details>")


def sent(results):
    """What each server really sent, as it was looked at."""
    rows = []
    for play, name in PLAY_NAMES.items():
        for key, server in results.servers.items():
            if one := results.sent(play, key):
                rate = f"{one['kbps'] / 1000:.1f} Mbit/s" if one.get("kbps") else "the file's own"
                rows.append(f"<tr><td>{text(name)}<td>{text(server)}<td>{one['width']} × {one['height']}<td>{text(one['video'])}"
                            f"<td>{text(one['audio'])}, {one['channels']} channels<td>{rate}"
                            f"<td>{text('; '.join(one['problems'])) or 'as asked'}")
    return ("<h2>What was sent</h2><p>Each stream was saved and looked at, as a server that sends less has less to do.</p>"
            "<div class='scroll'><table class='plain'><tr><th>Playback<th>Server<th>Picture<th>Video<th>Sound<th>Bitrate<th>"
            + "".join(rows) + "</table></div>") if rows else ""


def frames(results):
    pictures = []
    for key, server in results.servers.items():
        for said in results.details("served.hdr", key)[:1]:
            if re.fullmatch(r"[A-Za-z0-9+/=]+", said.get("frame", "")):
                pictures.append(f"<figure><img alt='' src='data:image/jpeg;base64,{said['frame']}'><figcaption>{text(server)}</figcaption></figure>")
    return ("<h3>The same frame of 4K HDR, as each server sent it</h3><p>Colors are converted for a screen without HDR. One "
            "that looks unlike the others wasn't.</p><div class='frames'>" + "".join(pictures) + "</div>") if pictures else ""


def every_figure(results):
    """The table of everything, for those who would rather read than look."""
    rows = []
    for section in SECTIONS:
        names = results.names(section)
        if names:
            rows.append(f"<tr class='part'><th colspan='{len(results.servers) + 1}'>{section}")
        for name in names:
            cells = ""
            for key in results.servers:
                value, apart = figure(results, name, key)
                cells += f"<td>{value}{' †' if results.odd(name, key) else ''}" + (f"<small>{apart}</small>" if apart else "")
            rows.append(f"<tr><th>{text(measure(name).title)}{cells}")
    return ("<h2 id='figures'>Every figure</h2><p>Medians, with the lowest and the highest under them. † can't be compared with the others.</p>"
            "<div class='scroll'><table class='plain all'><tr><th><th>" + "<th>".join(
                f"{text(name)}<small>{text(results.version(key))}</small>" for key, name in results.servers.items())
            + "".join(rows) + "</table></div>")


def versions(results):
    return ("<h2>Versions</h2><p>The images that were tested. With its digest, anyone can get the same one.</p>"
            "<div class='scroll'><table class='plain'><tr><th>Server<th>Version<th>Image<th>Digest" + "".join(
                f"<tr><th>{text(name)}<td>{text(version)}<td>{text(image)}<td><code>{text(digest)}</code>"
                for name, version, image, digest in results.versions())
            + "</table></div><table class='plain facts'>" + "".join(
                f"<tr><th>{name}<td>{text(value)}" for name, value in results.facts().items()) + "</table>")


def method(results):
    config = results.environment["config"]
    return (
        "<h2 id='method'>How it was measured</h2><ul>" + "".join(f"<li>{text(rule)}" for rule in RULES) + "</ul>" + problems(results)
        + "<h3>What's special about these servers</h3><ul>" + "".join(f"<li>{text(note)}" for note in results.notes()) + "</ul>"
        + "<h3>What isn't measured</h3><ul>" + "".join(f"<li>{text(line)}" for line in NOT_COVERED) + "</ul>"
        + f"<details><summary>All settings</summary><pre>{text(json.dumps(config, indent=2))}</pre></details>")


STYLE = """
:root{color-scheme:light dark;--page:#f6f9fb;--card:#fff;--ink:#0a1622;--soft:#526677;--line:#dbe5ec;--link:#0369a1}
@media(prefers-color-scheme:dark){:root{--page:#070e15;--card:#0f1e2c;--ink:#e9f2f8;--soft:#93a9ba;--line:#1d2f3f;--link:#7dd3fc}}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:64px}body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main,.in{max-width:1120px;margin:0 auto;padding:0 20px}main{padding-bottom:80px}a{color:var(--link)}
header{background:#0a1622;color:#e9f4fb;padding:22px 0 34px}header p{color:#a9c3d4}header .in{display:flex;flex-wrap:wrap;align-items:center;gap:0 24px}
.brand{display:flex;align-items:center;gap:11px;margin:0;color:#fff;font-weight:650;text-decoration:none}.brand svg{width:34px;height:34px;flex:none;border-radius:9px;box-shadow:0 0 0 1px #21384b}
.ways{display:flex;flex-wrap:wrap;gap:6px 20px;margin:0 0 0 auto}.ways a{color:#bcd3e2;text-decoration:none;font-size:14px}.ways a:hover{color:#fff}
h1{flex:0 0 100%;font-size:clamp(28px,4.4vw,46px);line-height:1.08;letter-spacing:-.028em;font-weight:740;margin:40px 0 12px;text-wrap:balance}header .lead{flex:0 0 100%;font-size:17px;margin:0}
.ran{flex:0 0 100%;display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin:20px 0 0;font-size:14px}.ran code{background:#1b3346;color:#d8e9f4;border-radius:9px;padding:8px 13px;font-size:13px}
nav{position:sticky;top:0;z-index:2;background:var(--card);border-bottom:1px solid var(--line)}nav .in{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;padding:0 10px}nav a{flex:none;padding:13px 10px;color:var(--soft);text-decoration:none;font-size:14px;font-weight:560}nav a:hover{color:var(--link)}
main>.servers{margin-top:28px}h2{font-size:26px;letter-spacing:-.018em;line-height:1.2;margin:52px 0 6px}
h3{font-size:15px;margin:22px 0 0}p{margin:4px 0 14px;color:var(--soft)}small{color:var(--soft)}
.servers{display:flex;flex-wrap:wrap;gap:6px 20px;color:var(--ink)}.servers i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,460px),1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}.card h3{margin:0}.card p{font-size:13px;margin:2px 0 8px}.card .foot{margin:6px 0 0;font-size:12px}
.card table{width:100%;border-collapse:collapse}.card th{font-weight:400;text-align:left;width:92px;overflow-wrap:anywhere;vertical-align:middle}
.card td{padding:4px 0}.card td:last-child{width:172px;padding-left:12px;line-height:1.25}.card td small{display:block;font-size:11px}
@media(min-width:520px){.card td:last-child{width:190px}}
.several td{padding:1px 0}.several tr:has(th:not(:empty)) td{padding-top:8px}.several .count{float:left;width:14px;line-height:14px}.several .bar{margin-left:16px}.several td:last-child small{display:none}
.bar{position:relative}.bar div{height:14px;border-radius:0 4px 4px 0}
.bar u{position:absolute;top:50%;height:0;border-top:1.25px solid var(--ink);opacity:.75}.bar u:before,.bar u:after{content:'';position:absolute;top:-4px;height:7px;border-left:1.25px solid var(--ink)}.bar u:before{left:0}.bar u:after{right:0}
.odd{background-image:repeating-linear-gradient(45deg,transparent 0 3px,color-mix(in srgb,var(--card) 60%,transparent) 3px 6px)}.none{color:var(--soft)}
.chart{position:relative;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
svg{display:block;width:100%;height:auto}svg text{fill:var(--soft);font-size:12px}.line{fill:none;stroke-width:2.25;stroke-linejoin:round}
.dot{stroke:var(--card);stroke-width:2}.grid{stroke:var(--line)}#cursor{stroke:var(--soft)}
#tip{position:absolute;top:14px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 11px;font-size:13px;pointer-events:none;white-space:pre;display:none}
.scroll{overflow-x:auto}.plain{border-collapse:collapse;font-size:14px}.plain th,.plain td{text-align:left;padding:5px 18px 5px 0;border-bottom:1px solid var(--line);vertical-align:top;font-variant-numeric:tabular-nums}.plain th{font-weight:500}.facts{margin-top:18px}code{font-size:12px;overflow-wrap:anywhere}
.all{width:100%}.all small{display:block;font-weight:400;font-size:11px}.all .part th{padding-top:22px;font-weight:600;font-size:15px}.all th:first-child{min-width:190px}
.frames{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}figure{margin:0}img{width:100%;border-radius:8px;display:block}figcaption{font-size:13px;padding-top:4px}
details{margin:6px 0 16px}summary{cursor:pointer;color:var(--soft)}details p{margin:8px 0}pre{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;font-size:12px}ul{padding-left:20px}li{margin:3px 0}
"""
SCRIPT = """
const chart=document.getElementById('curve');
if(chart){const lines=JSON.parse(document.getElementById('curve-data').textContent),tip=document.getElementById('tip'),cursor=document.getElementById('cursor'),d=chart.dataset;
chart.addEventListener('pointermove',e=>{const box=chart.getBoundingClientRect(),x=(e.clientX-box.left)/box.width*900;
const s=Math.max(0,Math.min(d.end,(x-d.left)/(900-d.left-d.right)*d.end));
cursor.setAttribute('x1',x);cursor.setAttribute('x2',x);cursor.setAttribute('visibility','visible');
tip.textContent=s.toFixed(1)+' s\\n'+Object.entries(lines).map(([n,p])=>n+': '+(p.filter(q=>q[0]<=s).pop()||[0,0])[1].toLocaleString('en')).join('\\n');
tip.style.display='block';tip.style.left=Math.min(e.clientX-box.left+24,box.width-170)+'px'});
chart.addEventListener('pointerleave',()=>{tip.style.display='none';cursor.setAttribute('visibility','hidden')})}
"""
