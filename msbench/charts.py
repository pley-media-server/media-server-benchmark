"""The charts of a shared result, as SVG files that GitHub shows in a light and a dark theme."""

import html
import math
import re

from .measures import better, measure, shown
from .servers import SERVERS

COLORS = [("#1b6420", "#42b660"), ("#8430b3", "#aa45e0"), ("#ebb417", "#ffc822"), ("#137fe9", "#6eb0fe"), ("#e65803", "#cf5717"),
          ("#d6337c", "#f472b6"), ("#0b8a94", "#2dd4bf"), ("#64748b", "#94a3b8")]
"""A light and a dark one for each server, by its name: close to its own where it has one, and far enough from each other for
people who see less color."""
PALE = {"#ebb417"}
"""Those that take a dark tick on them in the light theme. In the dark one, all do."""
EDGES = {"#ebb417": "#96690a"}
"""The darker outline of one that is too pale for white paper, and its line in a chart of lines."""
INK = {"light": ("#1f2328", "#59636e", "#d1d9e0", "#ffffff"), "dark": ("#f0f6fc", "#9198a1", "#3d444d", "#0d1117")}
"""Words, quieter words, lines, and what is behind."""
WIDE = 900
LONGEST = 22
"""More letters of a server's name don't fit beside its bar."""
text = html.escape


def place(results, key):
    """Which of the colors is a server's: its own in every report, whoever else is in it. Those that someone named in
    their settings have the others."""
    known = sorted(SERVERS)
    if key in known:
        return known.index(key)
    others = [name for name in results.servers if name not in known]
    free = [*range(len(known), len(COLORS)), *(number for number, name in enumerate(known) if name not in results.servers)]
    return free[others.index(key) % len(free)]


def color(results, key, theme="light"):
    return COLORS[place(results, key)][theme == "dark"]


def edge(fill):
    return EDGES.get(fill, fill)


def label(server):
    return text(server if len(server) <= LONGEST else server[:LONGEST - 1] + "…")


def labels(results):
    """How wide the servers' names are."""
    return max(92, 8 + 7.2 * max(min(len(server), LONGEST) for server in results.servers.values()))


def svg(height, body, theme, says):
    ink, soft, line, page = INK[theme]
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {WIDE} {height:.0f}' role='img' aria-label='{text(says, True)}'>"
        f"<style>text{{font:13px system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;fill:{ink}}}"
        f".soft{{fill:{soft};font-size:12px}}.small{{fill:{soft};font-size:11px}}.title{{font-weight:600;font-size:14px}}"
        f".bold{{font-weight:600}}.grid{{stroke:{line}}}.line{{fill:none;stroke-width:2.25;stroke-linejoin:round}}"
        f".dot{{stroke:{page};stroke-width:2}}.card{{fill:none;stroke:{line}}}.spread{{stroke:{ink};stroke-width:1.25}}"
        f".track{{fill:{line};opacity:.45}}</style>"
        f"<defs><pattern id='odd' width='6' height='6' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
        f"<rect width='3' height='6' fill='{page}' opacity='.55'/></pattern></defs>{body}</svg>\n")


def bar(x, y, wide, fill, height=13):
    """A bar that starts straight and ends round."""
    wide, r = max(wide, 1.5), min(4, max(wide, 1.5) / 2)
    return (f"<path d='M{x:.1f},{y:.1f}h{wide - r:.1f}a{r:.1f},{r:.1f} 0 0 1 {r:.1f},{r:.1f}v{height - 2 * r:.1f}"
            f"a{r:.1f},{r:.1f} 0 0 1 -{r:.1f},{r:.1f}h-{wide - r:.1f}z' fill='{fill}'"
            + (f" stroke='{edge(fill)}'" if edge(fill) != fill else "") + "/>")


def panel(results, name, theme, x, y, wide):
    """One measure: a bar for each server, with its median and how far its figures were apart. And its height."""
    what, rows = measure(name), list(results.servers.items())
    # Of 1, 2 and 4 streams at once, all have the same scale.
    family = [other for other in results.values if re.sub(r"\.\d+$", "", other) == re.sub(r"\.\d+$", "", name)]
    highest = max((results.spread(other, key) or (0, results.median(other, key) or 0))[1] for other in family for key, _ in rows) or 1
    names = labels(results)
    bars, left, row = wide - 32 - names - 128, x + 16 + names, 25
    height = 58 + row * len(rows)
    out = [f"<rect class='card' x='{x + .5}' y='{y + .5}' width='{wide - 1}' height='{height - 1}' rx='10'/>",
           f"<text class='title' x='{x + 16}' y='{y + 25}'>{text(what.title)}</text>",
           f"<text class='soft' x='{x + 16}' y='{y + 42}'>{better(what)}</text>"]
    for number, (key, server) in enumerate(rows):
        at, median, spread = y + 52 + number * row, results.median(name, key), results.spread(name, key)
        out.append(f"<text x='{x + 16}' y='{at + 13}'>{label(server)}</text>")
        if median is None:
            out.append(f"<text class='soft' x='{left + bars + 10}' y='{at + 13}'>no result</text>")
            continue
        out.append(bar(left, at + 2, bars * median / highest, color(results, key, theme)))
        odd = results.odd(name, key)
        if odd:
            out.append(bar(left, at + 2, bars * median / highest, "url(#odd)"))
        if spread:
            low, high = left + bars * spread[0] / highest, left + bars * spread[1] / highest
            out.append(f"<path class='spread' d='M{low:.1f},{at + 8.5}H{high:.1f}M{low:.1f},{at + 5.5}v6M{high:.1f},{at + 5.5}v6'/>")
        out.append(f"<text class='bold' x='{left + bars + 10}' y='{at + 13}'>{shown(median, what.unit, results.most(name))}{results.mark(name, key)}</text>")
    return "".join(out), height


def panels(results, names, theme, says):
    """Measures side by side, two in a row."""
    gap, wide = 14, (WIDE - 14) / 2
    body, y = "", 0
    for first in range(0, len(names), 2):
        tallest = 0
        for column, name in enumerate(names[first:first + 2]):
            part, height = panel(results, name, theme, column * (wide + gap), y, wide)
            body, tallest = body + part, max(tallest, height)
        y += tallest + gap
    marks = "".join(results.mark(name, key) for name in names for key in results.servers if results.median(name, key) is not None)
    for mark, says_it in (("†", "† and striped: the server didn't send what was asked for, so don't compare this result."), ("*", "* has a note under “All numbers”.")):
        if mark in marks:
            body += f"<text class='small' x='2' y='{y + 2}'>{says_it}</text>"
            y += 20
    return svg(y - gap, body, theme, says)


def titles(results, paint):
    """How the library fills during the first round's scan: what is inside of the chart's SVG, its height, and each
    server's line; or `None`. `paint` gives the color of a server's line."""
    lines = {key: details[0]["curve"] for key in results.servers if (details := results.details("scan.listed", key))}
    if not lines:
        return None
    height, left, right, top, bottom = 320, 56, 16, 12, 30
    end = max(points[-1][0] for points in lines.values()) or 1
    most = max(points[-1][1] for points in lines.values()) or 1
    step = next(step for step in (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1200, 1800, 3600, 7200, 1e9) if end / step <= 10)

    def x(seconds):
        return left + seconds / end * (WIDE - left - right)

    def y(count):
        return height - bottom - count / most * (height - top - bottom)

    parts = []
    for share in (0, 0.25, 0.5, 0.75, 1):
        at = y(most * share)
        parts.append(f"<line class='grid' x1='{left}' x2='{WIDE - right}' y1='{at:.1f}' y2='{at:.1f}'/>"
                     f"<text class='soft' x='{left - 8}' y='{at + 4:.1f}' text-anchor='end'>{round(most * share):,}</text>")
    for tick in range(math.floor(end / step) + 1):
        at = tick * step
        label = f"{at:.0f} s" if step < 60 else f"{at / 60:.0f} min"
        parts.append(f"<text class='soft' x='{x(at):.1f}' y='{height - 8}' text-anchor='middle'>{label}</text>")
    for key, points in lines.items():
        # A server has what it last counted until it counts more.
        path = f"M{x(0):.1f},{y(0):.1f}"
        for (at, count), (_, before) in zip(points, [[0, 0], *points]):
            path += f"L{x(at):.1f},{y(before):.1f}L{x(at):.1f},{y(count):.1f}"
        parts.append(f"<path class='line' d='{path}' style='stroke:{paint(key)}'/><circle class='dot' "
                     f"cx='{x(points[-1][0]):.1f}' cy='{y(points[-1][1]):.1f}' r='4.5' style='fill:{paint(key)}'/>")
    return "".join(parts), height, {"end": end, "left": left, "right": right, "top": top, "bottom": bottom}, lines


def titles_svg(results, theme):
    """The same with its legend, as a file."""
    drawn = titles(results, lambda key: edge(color(results, key, theme)))
    if not drawn:
        return None
    body, height, _, lines = drawn
    legend, x, y = "", 56, 4
    for key, points in lines.items():
        name, seconds = results.servers[key], shown(points[-1][0], "s")
        wide = 44 + 7.2 * (min(len(name), LONGEST) + len(seconds))
        if x + wide > WIDE and x > 56:
            x, y = 56, y + 20
        legend += (f"<rect x='{x}' y='{y}' width='11' height='11' rx='3' fill='{color(results, key, theme)}' stroke='{edge(color(results, key, theme))}'/>"
                   f"<text x='{x + 17}' y='{y + 10}'>{label(name)} <tspan class='soft'>{seconds}</tspan></text>")
        x += wide
    return svg(height + y + 22, f"{legend}<g transform='translate(0 {y + 22})'>{body}</g>", theme, "Titles listed during the scan")
