"""What a server uses: its container's processor time, memory and disk, as the kernel counts them."""

import glob
import os
import threading
import time
from dataclasses import dataclass

CGROUPS = "/hostcg"
QUIET = 0.12
"""Less than this much of one core, over some seconds, is a server at rest."""


def find_cgroup(container, root=CGROUPS):
    """The container's folder of counters: where it is depends on how Docker was set up."""
    for path in (f"{root}/docker/{container}", f"{root}/system.slice/docker-{container}.scope"):
        if os.path.isdir(path):
            return path
    found = glob.glob(f"{root}/**/*{container}*", recursive=True)
    for path in found:
        if os.path.exists(f"{path}/cpu.stat") and os.path.exists(f"{path}/memory.stat"):
            return path
    raise RuntimeError("The container's counters weren't found. The benchmark needs cgroup v2, which Docker uses on "
                       "every current Linux and in its desktop apps.")


@dataclass(frozen=True)
class Used:
    """What a server used while something was measured."""
    cpu: float
    """Processor seconds."""
    memory: int
    """The most bytes at once."""
    seconds: float
    read: int
    """Bytes from the disk: what was in the system's memory already isn't counted."""
    written: int

    @property
    def cores(self):
        return self.cpu / self.seconds


class Meter(threading.Thread):
    def __init__(self, cgroup, every=0.25):
        super().__init__(daemon=True)
        self.cgroup, self.every = cgroup, every
        self.peak, self.running = 0, True
        self.disk_before = self.disk()
        self.history = [(time.perf_counter(), self.cpu())]
        self.start()

    def cpu(self):
        """Processor seconds so far."""
        with open(f"{self.cgroup}/cpu.stat") as file:
            return int(file.readline().split()[1]) / 1e6

    def memory(self):
        """The bytes it holds itself: not the files the system keeps in memory for it, which it gives back."""
        with open(f"{self.cgroup}/memory.stat") as file:
            said = dict(line.split() for line in file)
        return int(said["anon"]) + int(said["shmem"])

    def disk(self):
        """The bytes read from disks and written to them so far."""
        try:
            with open(f"{self.cgroup}/io.stat") as file:
                said = [dict(word.split("=") for word in line.split()[1:]) for line in file]
        except FileNotFoundError:
            return 0, 0
        return tuple(sum(int(disk.get(name, 0)) for disk in said) for name in ("rbytes", "wbytes"))

    def run(self):
        while self.running:
            self.history.append((time.perf_counter(), self.cpu()))
            self.peak = max(self.peak, self.memory())
            time.sleep(self.every)

    def cores(self, seconds):
        """The cores used on average over the last `seconds`, or `None` before that long has passed."""
        last_time, last_cpu = self.history[-1]
        for at, cpu in reversed(self.history):
            if last_time - at >= seconds:
                return (last_cpu - cpu) / (last_time - at)
        return None

    def worked(self):
        """When it last used as much as a third of a core between two looks."""
        history = self.history
        for (before, cpu_before), (at, cpu) in zip(reversed(history[:-1]), reversed(history)):
            if cpu - cpu_before > (at - before) / 3:
                return at
        return history[0][0]

    def quiet(self, seconds=4):
        cores = self.cores(seconds)
        return cores is not None and cores < QUIET

    def end(self):
        """Stops, and gives what was used since it began."""
        self.running = False
        began, cpu = self.history[0]
        read, written = (now - before for now, before in zip(self.disk(), self.disk_before))
        return Used(self.cpu() - cpu, max(self.peak, self.memory()), time.perf_counter() - began, read, written)
