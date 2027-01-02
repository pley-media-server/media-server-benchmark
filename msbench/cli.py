"""The command: ./bench doctor, list, run, report, add, site, new, try, clean."""

import argparse
import datetime
import json
import os
import re
import sys
import time

from . import VERSION, report, share, site, trial
from .config import PROFILES, ConfigError, in_bytes, load
from .docker import LABEL, DockerError, docker, has_image, info, labelled
from .results import BUSY
from .run import ROOT, Run, busy
from .servers import ADAPTERS, BROKEN, BUILT_IN, NAME, SERVERS
from .tests import ALL, TESTS, described, needs_films, needs_library

DEFAULT_CONFIG = "benchmark.toml"


def main(arguments=None):
    parser = argparse.ArgumentParser(prog="bench", description="Measures media servers on your own computer.")
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)

    def settings(command):
        command.add_argument("-c", "--config", help=f"a file of settings ({DEFAULT_CONFIG}, where it exists)")
        command.add_argument("-p", "--profile", default="standard", choices=PROFILES, help="what the settings start from")
        command.add_argument("--servers", help=f"some of: {', '.join(sorted(SERVERS))}, or those in your settings")
        command.add_argument("--tests", help=f"some of: {', '.join(TESTS)}, or parts of them, such as playback.hdr: "
                                                "./bench list has all")
        command.add_argument("--rounds", type=int, help="how often everything is done")
        command.add_argument("--videos", type=int, help="the size of the library")
        command.add_argument("--set", action="append", default=[], metavar="SETTING=VALUE", help="any other setting")

    settings(commands.add_parser("doctor", help="says whether this computer is ready, and what a run would do"))
    commands.add_parser("list", help="lists the servers and the tests to choose from")
    run = commands.add_parser("run", help="runs the benchmark")
    settings(run)
    run.add_argument("-o", "--output", help="the folder for what is measured (runs/<date and time>)")
    again = commands.add_parser("report", help="makes the report of a finished run again")
    again.add_argument("folder", help="the run's folder, such as runs/2030-01-31-2000")
    sharing = commands.add_parser("add", help="adds a run to the results in this repository, without anything of yours")
    sharing.add_argument("folder", nargs="?", help="the run's folder, such as runs/2030-01-31-2000")
    sharing.add_argument("--again", action="store_true", help="makes the pages of all results anew, such as after a change to the report")
    sharing.add_argument("--note", default="", help="what a reader should know, such as what computer it is")
    pages = commands.add_parser("site", help="makes the website of all results in this repository, as GitHub Pages shows it")
    pages.add_argument("-o", "--output", default=os.path.join(ROOT, "site"), help="the folder for it (site)")
    pages.add_argument("--from", dest="results", default=share.RESULTS, metavar="FOLDER", help="other results, such as your own in runs")
    pages.add_argument("--url", default="", help="where it will be, for the picture that links to it have in a chat")
    own = commands.add_parser("new", help="begins an adapter for a server of your own")
    own.add_argument("name", help="what to call it, in small letters, digits and dashes")
    own.add_argument("--image", help="its Docker image")
    own.add_argument("--port", type=int, default=8080, help="where it listens in its container")
    trying = commands.add_parser("try", help="says whether a server's adapter does all it has to, in a few minutes")
    trying.add_argument("name", help="a server, such as your own")
    trying.add_argument("-c", "--config", help=f"a file of settings ({DEFAULT_CONFIG}, where it exists)")
    clean = commands.add_parser("clean", help="removes what the benchmark made in Docker")
    clean.add_argument("--keep-media", action="store_true", help="keeps the movies and libraries for the next run")
    clean.add_argument("-y", "--yes", action="store_true", help="doesn't ask first")
    said = parser.parse_args(arguments)
    try:
        return {"doctor": doctor, "list": listing, "run": start, "report": rewrite, "add": add, "site": website, "clean": tidy,
                "new": new, "try": attempt}[said.command](said)
    except (ConfigError, DockerError, share.ShareError) as error:
        print(f"bench: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped. ./bench clean removes what is left in Docker.", file=sys.stderr)
        return 130


def settings_file(said):
    return said.config or (DEFAULT_CONFIG if os.path.exists(DEFAULT_CONFIG) else None)


def configured(said):
    changes = []
    for name in ("servers", "tests"):
        if getattr(said, name) is not None:
            changes.append({name: [word.strip().lower() for word in getattr(said, name).split(",") if word.strip()]})
    if said.rounds is not None:
        changes.append({"rounds": said.rounds})
    if said.videos is not None:
        changes.append({"library": {"videos": said.videos}})
    return load(settings_file(said), said.profile, [*changes, *said.set])


def listing(said):
    print("Servers, for --servers:")
    for kind, server in sorted(SERVERS.items(), key=lambda said: (said[1].own, said[0])):
        print(f"  {kind:26}{server.image}{' (your own)' if server.own else ''}")
    for name, problem in BROKEN.items():
        print(f"  {name:26}can't be used. {problem}")
    print("\nTests, for --tests: a whole group, or parts of one")
    for group in TESTS:
        print(f"  {group}" if group not in ALL else f"  {group:26}{ALL[group].says}")
        for name, test in ALL.items():
            if name.startswith(f"{group}."):
                print(f"    {name:24}{test.says}")
    print("\nSuch as: ./bench run --servers jellyfin,plex --tests library.scan,playback")
    return 0


def lacking(config, docker_said):
    """What keeps a run from being possible here."""
    found, limits = [], config["limits"]
    if docker_said.get("CgroupVersion", "1") != "2":
        found.append("Docker uses cgroup v1. The benchmark reads what servers use from cgroup v2, which takes Docker 20.10 and a "
                     "Linux of 2020 or newer.")
    if not docker_said.get("MemoryLimit", True):
        found.append("Docker can't limit or count memory here. On a Raspberry Pi, cgroup_enable=memory in /boot/firmware/cmdline.txt "
                     "turns that on.")
    if docker_said["NCPU"] < limits["cpus"]:
        found.append(f"limits.cpus asks for {limits['cpus']} cores, and Docker has {docker_said['NCPU']}.")
    if docker_said["MemTotal"] < in_bytes(limits["memory"]) + 2e9:
        found.append(f"limits.memory gives a server {limits['memory']}, and the load generator takes up to 2 GB more.")
    return found


def doctor(said):
    config = configured(said)
    docker_said = info()
    cpus, cores = config["limits"]["cpus"], docker_said["NCPU"]
    print(f"Docker {docker_said['ServerVersion']}: {cores} cores, {docker_said['MemTotal'] / 1e9:.0f} GB of memory")
    problems = lacking(config, docker_said)
    for problem in problems:
        print(f"  {problem}")
    if cpus <= cores < cpus + 2:
        print(f"  With {cpus} cores for a server, the load generator has none of its own. Fewer in limits.cpus are fairer.")
    if busy() > BUSY:
        print("  Other programs are busy on this computer. Close them before a run, or servers seem slower than they are.")
    print(f"Tests: {described(config['tests'])}, in {config['rounds']} round(s)")
    if needs_library(config["tests"]):
        print(f"Library: {config['library']['videos']:,} videos" if not config["library"]["movies_folder"] else "Library: your own")
    for name in config["servers"]:
        entry = config["server"].get(name, {})
        image = entry.get("image", SERVERS[entry.get("type", name)].image)
        print(f"  {name}: {image}{'' if has_image(image) else ' (to be pulled)'}")
    if needs_films(config["tests"]) and config["films"]["source"] == "blender":
        print("Test movies: 1.2 GB to download, the first time")
    print("Not ready." if problems else "Ready.")
    return 1 if problems else 0


def start(said):
    config = configured(said)
    folder = said.output or os.path.join(ROOT, "runs", datetime.datetime.now().strftime("%Y-%m-%d-%H%M"))
    if os.path.exists(f"{folder}/results.jsonl"):
        raise ConfigError(f"{folder} has results already")
    if problems := lacking(config, info()):
        raise ConfigError(" ".join(problems))
    began = time.monotonic()
    run = Run(config, folder)
    try:
        run.go()
    finally:
        # What was measured until then is worth a report too.
        if os.path.exists(f"{folder}/environment.json") and os.path.getsize(f"{folder}/results.jsonl"):
            print(f"Report: {report.write(folder)}")
    print(f"Done in {(time.monotonic() - began) / 60:.0f} minutes.")
    return 0


def rewrite(said):
    try:
        print(report.write(said.folder))
    except (FileNotFoundError, NotADirectoryError, json.JSONDecodeError) as error:
        raise ConfigError(f"{said.folder} has no results: {error}") from None
    return 0


def website(said):
    many = site.build(said.output, said.results, said.url)
    print(f"{many} result{'s' if many != 1 else ''}. Open {os.path.join(said.output, 'index.html')}")
    return 0


def add(said):
    if said.again:
        for name in share.again():
            print(f"  results/{name}")
        return 0
    if not said.folder:
        raise share.ShareError("Which run? ./bench add runs/<date>")
    target = share.add(said.folder, said.note)
    print(f"Added {os.path.relpath(target, ROOT)}, and a line to results/README.md.")
    print("Look through the folder before you commit it: what is in it will be public. The servers' logs aren't.")
    return 0


def new(said):
    """Writes a server's class with everything in it that is still to be said."""
    path = os.path.join(ADAPTERS, f"{said.name}.py")
    if not re.fullmatch(NAME, said.name) or said.name in BUILT_IN:
        raise ConfigError(f"{said.name!r} can't be its name: small letters, digits and dashes, and none of {', '.join(BUILT_IN)}")
    words = [word.capitalize() for word in said.name.split("-") if word]
    with open(os.path.join(os.path.dirname(trial.__file__), "servers", "template.txt")) as file:
        text = file.read()
    for name, value in {"name": said.name, "Name": " ".join(words), "image": said.image or f"{said.name}:latest",
                        "port": str(said.port), "Class": re.sub(r"^(?=\d)", "Server", "".join(words))}.items():
        text = text.replace("{{%s}}" % name, value)
    try:
        with open(path, "x") as file:
            file.write(text)
    except FileExistsError:
        raise ConfigError(f"adapters/{said.name}.py is there already") from None
    print(f"Made adapters/{said.name}.py. Write its methods, then: ./bench try {said.name}")
    return 0


def attempt(said):
    config = load(settings_file(said), "quick", [trial.SETTINGS, {"servers": [said.name]}])
    if problems := lacking(config, info()):
        raise ConfigError(" ".join(problems))
    run = trial.Trial(config, os.path.join(ROOT, "runs", f"try-{said.name}"))
    good = run.go()
    print(f"\n{run.right} right, {run.wrong} wrong. Its log: runs/try-{said.name}/logs")
    print(f"Next: ./bench run -p quick --servers {said.name}" if good else "Mend the first one first: others can follow from it.")
    return 0 if good else 1


def tidy(said):
    """Removes only what has the benchmark's label. Servers' images stay: others may use them."""
    found = [(kind, name) for kind in ("container", "volume", "network", "image") for name in labelled(kind)
             if not (said.keep_media and name == "msb-media")]
    if not found:
        print("There is nothing to remove.")
        return 0
    for kind, name in found:
        print(f"  {kind} {name}")
    if not said.yes and input(f"Remove these {len(found)}? [y/N] ").strip().lower() not in ("y", "yes"):
        return 1
    for kind, name in found:
        docker(*{"container": ("rm", "-f"), "volume": ("volume", "rm"), "network": ("network", "rm"),
                 "image": ("image", "rm")}[kind], name)
    print(f"Removed. The servers' images stay: docker image rm removes those. (Label: {LABEL})")
    return 0
