"""How fast the cores are that the servers get, at this moment. Other programs, heat, or a system that moves the work to
its slower cores make every server seem slow, and from inside of Docker on macOS and Windows that isn't seen otherwise.

It is counted against the processor time it took, so that what the server itself still does has no part in it.

And how long the disk takes to say that a few bytes are safely on it, as a database waits for with every change. When
another program writes much that can be a hundred times longer than usual, while the cores have nothing to do."""

import hashlib
import multiprocessing
import os
import statistics
import sys
import time

BLOCK = bytes(1 << 18)


def work(seconds):
    """How many bytes it gets through in a second of processor time."""
    until, began, done = time.perf_counter() + seconds, time.process_time(), 0
    counted = hashlib.sha256()
    while time.perf_counter() < until:
        counted.update(BLOCK)
        done += len(BLOCK)
    return done / max(time.process_time() - began, 1e-6)


def pace(cores, bursts=4, seconds=0.06):
    with multiprocessing.Pool(cores) as pool:
        # The first has the cores wake up.
        return statistics.median(statistics.mean(pool.map(work, [seconds] * cores, 1)) for _ in range(bursts + 1))


def disk(writes=12, path="/tmp/msb-pace"):
    """The mean wait for a write of 4 kB, in milliseconds: it is the slow ones among them that hold a server up."""
    file = os.open(path, os.O_WRONLY | os.O_CREAT)
    try:
        waits = []
        for number in range(writes):
            os.pwrite(file, bytes([number]) * 4096, 0)
            began = time.perf_counter()
            os.fsync(file)
            waits.append(time.perf_counter() - began)
            time.sleep(0.01)
        return statistics.mean(waits) * 1000
    finally:
        os.close(file)
        os.remove(path)


if __name__ == "__main__":
    print(round(pace(int(sys.argv[1])) / 1e6), round(disk(), 1))
