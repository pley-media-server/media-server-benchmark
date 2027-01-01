"""Docker, by its command. Everything the benchmark makes there has its label, and only that is ever removed."""

import json
import subprocess

LABEL = "media-server-benchmark"
PREFIX = "msb"


class DockerError(Exception):
    pass


def docker(*arguments, check=True, timeout=None, show=False):
    """Runs a command and gives what it says."""
    command = ["docker", *map(str, arguments)]
    try:
        said = subprocess.run(command, text=True, timeout=timeout, stdout=None if show else subprocess.PIPE,
                              stderr=None if show else subprocess.PIPE)
    except FileNotFoundError:
        raise DockerError("Docker isn't installed: https://docs.docker.com/get-docker/") from None
    if check and said.returncode:
        raise DockerError(f"docker {arguments[0]}: {(said.stderr or '').strip()[-600:] or 'it failed'}")
    return (said.stdout or "").strip()


def info():
    said = json.loads(docker("info", "--format", "{{json .}}"))
    if said.get("ServerErrors"):
        raise DockerError(f"Docker isn't running: {said['ServerErrors'][0]}")
    return said


def has_image(image):
    return bool(docker("image", "inspect", image, "--format", "ok", check=False))


def labelled(kind):
    """The names of the benchmark's own "container"s, "volume"s, "network"s or "image"s."""
    words = {
        "container": ("ps", "-a", "--format", "{{.Names}}"), "volume": ("volume", "ls", "--format", "{{.Name}}"),
        "network": ("network", "ls", "--format", "{{.Name}}"), "image": ("images", "--format", "{{.Repository}}:{{.Tag}}"),
    }[kind]
    return docker(*words, "--filter", f"label={LABEL}").split()


def exec_json(container, arguments, timeout, log):
    """Runs a step in the load generator, and gives each line of JSON as it comes."""
    command = ["docker", "exec", container, "timeout", "-k", "5", str(int(timeout)), *arguments]
    process, failed = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log, text=True), False
    try:
        for line in process.stdout:
            if line.startswith("{"):
                said = json.loads(line)
                failed = failed or said["measure"] == "error"
                yield said
        code = process.wait()
        if code and not failed:
            yield {"measure": "error", "value": None, "detail": {
                "error": f"It took longer than {timeout:.0f} seconds." if code in (124, 137, 143) else f"It ended with {code}."}}
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
