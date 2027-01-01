"""The servers that can be tested: those that come with the benchmark, and your own from the folder adapters/.
docs/ADDING_A_SERVER.md says what each has to do."""

import glob
import importlib.util
import os
import re

from .base import Server
from .emby import Emby
from .jellyfin import Jellyfin
from .plex import Plex
from .pley import Pley
from .silo import Silo

BUILT_IN = {server.kind: server for server in (Emby, Jellyfin, Plex, Pley, Silo)}
ADAPTERS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "adapters")
NAME = r"[a-z0-9][a-z0-9-]{0,30}"


def load_own(folder):
    """The servers in `folder`, one to a file and named like it, and what is wrong with the files that can't be used: one
    that is half written doesn't keep the others from being tested."""
    found, broken = {}, {}
    for path in sorted(glob.glob(os.path.join(glob.escape(folder), "*.py"))):
        name = os.path.basename(path)[:-3]
        try:
            found[name] = load_one(name, path)
        except Exception as error:
            broken[name] = f"{type(error).__name__}: {error}"
    return found, broken


def load_one(name, path):
    if not re.fullmatch(NAME, name):
        raise ValueError("the file's name is the server's, in small letters, digits and dashes")
    if name in BUILT_IN:
        raise ValueError(f"{name} comes with the benchmark: give yours another name")
    said = importlib.util.spec_from_file_location(f"msb_adapter_{name.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(said)
    said.loader.exec_module(module)
    classes = [value for value in vars(module).values()
               if isinstance(value, type) and issubclass(value, Server) and value.__module__ == module.__name__]
    if len(classes) != 1:
        raise ValueError(f"it should have one class of a Server, and has {len(classes)}")
    classes[0].kind, classes[0].own = name, True
    classes[0].name = classes[0].name or name
    return classes[0]


OWN, BROKEN = load_own(ADAPTERS)
SERVERS = {**BUILT_IN, **OWN}
