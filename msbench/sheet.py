"""A result as GitHub shows it: the README.md of its folder, with its charts beside it."""

import json

from . import charts
from .config import DEFAULTS
from .measures import PLAY_NAMES, SECTIONS, measure
from .method import RULES, TESTS
from .page import listed
from .results import figure, rate, size


USED = ("idle.memory", "scan.memory", "memory.transcode.1", "idle.cpu", "scan.cpu", "cost.transcode.1", "disk.data", "scan.written")
"""The resources that have a chart."""


def starred(mark):
    """Markdown takes a star for the start of slanted words."""
    return mark.replace("*", "\\*")


def cell(said):
    """Words as a table takes them: a name or an error can have signs in it that Markdown reads."""
    return str(said).replace("&", "&amp;").replace("<", "&lt;").replace("|", "\\|").replace("\n", " ").replace("`", "'").replace("[", "\\[")


def table(head, rows):
    return "\n".join([f"| {' | '.join(head)} |", f"|{'---|' * len(head)}", *(f"| {' | '.join(map(str, row))} |" for row in rows)])


def picture(name, says):
    return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="charts/{name}-dark.svg">\n'
            f'  <img src="charts/{name}-light.svg" alt="{says}" width="100%">\n</picture>')


def drawn(results):
    """{file: SVG} of the charts that this result has figures for."""
    found = {}
    playback = [name for name in results.names("Playback") if name.startswith("start.")]
    transcoding = [name for name in results.names("Transcoding") if name.startswith("speed.")]
    used = [name for name in USED if name in results.values]
    for theme in ("light", "dark"):
        for name, svg in {
            "glance": charts.panels(results, results.headline(), theme, "Overview") if results.headline() else None,
            "titles": charts.titles_svg(results, theme),
            "playback": charts.panels(results, playback, theme, "The wait for the first picture") if playback else None,
            "transcoding": charts.panels(results, transcoding, theme, "Transcoding speed") if transcoding else None,
            "resources": charts.panels(results, used, theme, "What each server uses") if used else None,
        }.items():
            if svg:
                found[f"{name}-{theme}.svg"] = svg
    return found


def sheet(results, note=""):
    said, servers = results.environment, results.servers
    limits, rounds = said["config"]["limits"], said["config"]["rounds"]
    files = drawn(results)
    out = [
        f"# {cell(said['processor'])}, {cell(said['date'])}",
        f"{cell(', '.join(servers.values()))}{': one at a time, each' if len(servers) > 1 else ''} with {limits['cpus']} cores and {size(limits['memory'])} of "
        f"memory, in {rounds} round{'s' if rounds != 1 else ''}. Method {said.get('method', 1)}.",
    ]
    if note:
        out.append(f"> {cell(note)}")
    for name, title, says in (
        ("glance", "Overview", ""), ("titles", "Titles listed during the scan", "How many videos each server listed, in the first round."),
        ("playback", "The wait for the first picture", "After pressing Play."),
        ("transcoding", "Transcoding speed", "On the processor, without a graphics chip. At 1×, a movie is converted exactly as fast as it plays."),
        ("resources", "What each server uses", "Memory, processor and disk. The tables below have the rest."),
    ):
        if f"{name}-light.svg" in files:
            out += [f"## {title}", *([says] if says else []), picture(name, title)]
    out += ["## All numbers", "The median, with the lowest and highest result under it. Don't compare a figure that has a †. One that has a \\* "
            "has a note under its table."]
    for section in SECTIONS:
        rows = []
        for name in results.names(section):
            row = [cell(measure(name).title)]
            for key in servers:
                value, apart = figure(results, name, key)
                row.append(value + starred(results.mark(name, key)) + "".join(f"<br><sub>{line}</sub>" for line in (rate(results, name, key), apart) if line))
            rows.append(row)
        if rows:
            out += [f"### {section}", table(["", *map(cell, servers.values())], rows)]
            if notes := results.footnotes(results.names(section)):
                out.append("<br>\n".join(f"{starred(mark)} {cell(listed(servers[key] for key in keys))}: {cell(why)}." for mark, keys, why in notes))
            if section in TESTS:
                out.append("<details>\n<summary>How this is measured</summary>\n\n"
                           + "\n\n".join(TESTS[section]["how"]) + "\n\n"
                           + "\n".join(f"- {line}" for line in TESTS[section]["caveats"]) + "\n</details>")
    sent = []
    for play in PLAY_NAMES:
        for key, server in servers.items():
            if one := results.sent(play, key):
                sent.append([
                    PLAY_NAMES[play], cell(server), f"{one['width']} × {one['height']}", cell(one["video"]),
                    f"{cell(one['audio'])}, {one['channels']} channels",
                    f"{one['kbps'] / 1000:.1f} Mbit/s" if one.get("kbps") else "same as the file",
                    cell("; ".join(one["problems"])) or "as requested"])
    if sent:
        out += ["## What each server sent", "Every stream was saved and checked, as a server that sends less has less to do. Its bitrate is only listed.",
                table(["Playback", "Server", "Picture", "Video", "Sound", "Bitrate", ""], sent)]
    out += [
        "## Versions",
        table(["Server", "Version", "Image", "Digest"],
              [[cell(name), cell(version), f"`{cell(image)}`", f"`{cell(digest)}`"] for name, version, image, digest in results.versions()]),
        table(["", ""], [[f"**{name}**", cell(value)] for name, value in results.facts().items()]),
        "## Methodology",
        "\n".join(f"- **{title}.** {says}" for title, says in RULES),
        f"[The methodology](../../docs/METHODOLOGY.md) has the rest. These results were taken with method {said.get('method', 1)}.",
    ]
    if found := results.problems():
        out += ["What to know about this run:", "\n".join(f"- **{cell(who)}**: {cell(what)}." for who, what in found)]
    if notes := results.notes():
        out += ["About the servers:", "\n".join(f"- {cell(note)}" for note in notes)]
    other = changed(said["config"])
    out += ["Settings that were changed:" if other else "All settings were the default ones.",
            *(["```json\n" + json.dumps(other, indent=2) + "\n```"] if other else []),
            "`results.jsonl` has every measurement, and `summary.json` and `results.csv` have the numbers above. `report.html` is the "
            "same report as a page that you can download and open."]
    return "\n\n".join(out) + "\n"


def changed(config, default=DEFAULTS):
    """The settings that aren't the default ones."""
    found = {}
    for name, value in config.items():
        known = default.get(name) if isinstance(default, dict) else None
        if isinstance(value, dict) and isinstance(known, dict) and name not in ("mix", "server"):
            if inner := changed(value, known):
                found[name] = inner
        elif value != known:
            found[name] = value
    return found
