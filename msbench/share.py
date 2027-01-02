"""Results that are kept in the repository: ./bench add."""

import json
import os
import re
import shutil

from . import report, sheet
from .results import Results

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = f"{ROOT}/results"
KNOWN = ("benchmark", "commit", "changed", "method", "command", "date", "started", "minutes", "processor", "architecture", "docker_cores", "docker_memory", "docker",
         "system", "kernel", "disk", "host", "load_generator_apart", "load", "cores", "config", "servers", "tools")
"""What a shared environment.json can say. Anything else stays with whoever ran it."""
HOME_ADDRESS = (r"(?<![\d.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2}(?![.\d])"
                r"|\bf(?:e80|[cd][0-9a-f]{2}):[0-9a-f:]+|\b[\w-]+\.(?:local|lan|home\.arpa)\b")
PRIVATE = re.compile(r"/(?:Users|home|root|mnt|srv|Volumes|volume\d*)/|/media/(?!library-|films|warm-up|\.parts)|\b[A-Za-z]:\\+\w"
                     r"|[\w.+-]+@[\w-]+\.\w+|" + HOME_ADDRESS)
"""What must not be in a shared result: folders of a person's own, mail addresses, names and addresses in a home network.
A version such as 4.10.3.0 isn't one."""
DEVICE = re.compile(r"/dev/(?:dri(?:/\w+)?|nvidia[\w-]*|kfd|video\d+)")


class ShareError(Exception):
    pass


def add(folder, note="", results=RESULTS):
    """Copies a run to the repository's results, without what is its owner's own, and gives its new folder."""
    try:
        with open(f"{folder}/environment.json") as file:
            environment = json.load(file)
        with open(f"{folder}/results.jsonl") as file:
            lines = [json.loads(line) for line in file]
    except (OSError, json.JSONDecodeError) as error:
        raise ShareError(f"{folder} has no results: {error}") from None
    if not lines:
        raise ShareError(f"{folder} has no results")
    if own := [said["name"] for said in environment["servers"].values() if said.get("own")]:
        raise ShareError(f"The adapter of {', '.join(own)} is only on this computer, so nobody could check its figures. Add it to "
                         "msbench/servers first: docs/ADDING_A_SERVER.md says how")
    environment, lines = cleaned(environment, lines)
    if found := PRIVATE.search(json.dumps([environment, lines, note])):
        raise ShareError(f"This would share {found[0]!r}. Is it in a setting, a server's name or the note?")
    name = base = f"{environment['date']}-{slug(environment['processor'])}"
    number = 1
    while os.path.exists(f"{results}/{name}"):
        number += 1
        name = f"{base}-{number}"
    target = f"{results}/{name}"
    os.makedirs(target)
    try:
        with open(f"{target}/environment.json", "w") as file:
            json.dump(environment | ({"note": note} if note else {}), file, indent=2)
        with open(f"{target}/results.jsonl", "w") as file:
            file.writelines(json.dumps(line) + "\n" for line in lines)
        write(target)
    except BaseException:
        shutil.rmtree(target)
        raise
    with open(f"{results}/README.md", "w") as file:
        file.write(index(results))
    return target


def again(results=RESULTS):
    """Makes everything that is made from measurements anew, and gives the results' names."""
    names = shared(results)
    for name in names:
        write(f"{results}/{name}")
    if os.path.isdir(results):
        with open(f"{results}/README.md", "w") as file:
            file.write(index(results))
    return names


def write(folder):
    """Everything of a shared result that is made from its measurements."""
    report.write(folder)
    for path, content in pages(folder).items():
        os.makedirs(os.path.dirname(f"{folder}/{path}"), exist_ok=True)
        with open(f"{folder}/{path}", "w") as file:
            file.write(content)


def pages(folder):
    results = Results(folder)
    return {"README.md": sheet.sheet(results, results.environment.get("note", ""))} | {
        f"charts/{name}": svg for name, svg in sheet.drawn(results).items()}


def cleaned(environment, lines):
    """The same without what could say whose it is."""
    environment = {name: environment[name] for name in KNOWN if name in environment}
    config = environment["config"]
    library = config["library"]
    own = bool(library["movies_folder"] or library["shows_folder"])
    if own:
        library = library | {"search": "(a word of their own)" if library["search"] else ""}
    # Of what Docker was told, the options' names and the graphics chips: a value can be a folder or a password.
    servers = {name: {key: [word.split("=")[0] for word in value if word.startswith("--") or DEVICE.fullmatch(word)]
                      if key == "docker_args" else value
                      for key, value in said.items()} for name, said in config["server"].items()}
    environment["config"] = config | {"library": library, "server": servers}
    kept = []
    for line in lines:
        detail = line.get("detail", {})
        if "error" in detail:
            # What failed can have a title of theirs in it, and the address that Docker gave the server.
            said = detail["error"].split(":")[0] if own else re.sub(HOME_ADDRESS, "(the server)", detail["error"])
            line = line | {"detail": detail | {"error": said}}
        kept.append(line)
    return environment, kept


def slug(words):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"\((?:r|tm)\)|\bcpu\b|@.*", " ", words.lower())).strip("-")[:40] or "computer"


def shared(results=RESULTS):
    """The folders of the results in the repository, the newest first."""
    if not os.path.isdir(results):
        return []
    return sorted((name for name in os.listdir(results) if os.path.exists(f"{results}/{name}/environment.json")), reverse=True)


def index(results=RESULTS):
    """The README.md over all results."""
    rows = []
    for name in shared(results):
        said = Results(f"{results}/{name}")
        facts, config = said.facts(), said.environment["config"]
        rows.append([
            f"[{said.environment['date']}]({name}/README.md)", sheet.cell(said.environment["processor"]),
            f"{config['limits']['cpus']} cores, {sheet.size(config['limits']['memory'])}", sheet.cell(facts["Library"]),
            sheet.cell(facts["Tests"]), str(config["rounds"]), "<br>".join(f"{sheet.cell(server)} {sheet.cell(version)}" for server, version, _, _ in said.versions()),
            sheet.cell(facts["Benchmark"]),
        ])
    return INDEX + (sheet.table(["Date", "Computer", "Each server had", "Library", "Tests", "Rounds", "Versions", "Benchmark"], rows) + "\n"
                    if rows else "There are none yet.\n")


INDEX = """# Results

Each was measured by someone on a computer of their own, and added with `./bench add`.
Its page has charts, every figure, the versions and what to keep in mind. They are all on
[the website](https://pley-media-server.github.io/media-server-benchmark/) too.

Compare servers within one result. Two results are of two computers, and often of two
versions of each server; where their method differs, their figures aren't even of the
same thing ([what changed](../docs/METHODOLOGY.md#versions-of-the-method)).

To add yours, [run the benchmark](../README.md#quick-start), then:

```sh
./bench add runs/<date> --note "What a reader should know of this computer"
```

It copies the measurements without the servers' logs and without any folder, title or
address of yours, makes the page, and adds a line to the table below. Look through the
new folder, then open a pull request with it. Add every result you have, and not the
one you like best: three rounds, with other programs closed, are worth the most.

"""
