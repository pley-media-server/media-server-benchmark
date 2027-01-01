"""Looks at what a server sent: whether it is what was asked for, and how much of the picture is left."""

import base64
import json
import os
import subprocess

from .player import KINDS

SECONDS = 60
"""How much of a film is compared, from its start."""


def describe(path):
    said = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,pix_fmt,width,height,color_transfer,channels", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout)
    video = next(stream for stream in said["streams"] if stream["codec_type"] == "video")
    audio = next((stream for stream in said["streams"] if stream["codec_type"] == "audio"), {})
    return {
        "video": video["codec_name"], "width": video["width"], "height": video["height"],
        "transfer": video.get("color_transfer", ""), "pixels": video.get("pix_fmt", ""), "audio": audio.get("codec_name", "none"),
        "channels": audio.get("channels", 0),
    }


def problems(kind, said, no_hdr):
    """What is wrong with it, for a client that plays H.264 and AAC and asked for this kind of playback. `no_hdr` is what
    the server's class says of one that stayed HDR."""
    wanted, found = KINDS[kind], []
    if said["video"] != "h264":
        found.append(f"its video is {said['video']}, which the client can't play")
    elif said.get("pixels", "yuv420p") not in ("yuv420p", "yuvj420p"):
        found.append(f"its video is {said['pixels']}, which the client can't play")
    if said["audio"] not in ("aac", "mp3"):
        found.append(f"its sound is {said['audio']}, which the client can't play")
    if said["channels"] > 2:
        found.append(f"its sound has {said['channels']} channels, where 2 were asked for")
    if said["height"] > wanted.height:
        found.append(f"it is {said['height']} lines high, where {wanted.height} were asked for")
    elif said["height"] < wanted.height * 0.7:
        found.append(f"it is only {said['height']} lines high, where {wanted.height} were asked for")
    if said["transfer"] in ("smpte2084", "arib-std-b67"):
        found.append(no_hdr)
    if wanted.kbps and said.get("kbps", 0) > wanted.kbps * 1.5:
        found.append(f"it takes {said['kbps']} kbit/s, where {wanted.kbps} were asked for")
    return found


def frame(path):
    """A small picture of what is shown 5 seconds in."""
    # Counted from its first frame: where a jump lands depends on how a stream is packed.
    picture = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path, "-an", "-vf",
         "setpts=PTS-STARTPTS,select='gte(t,5)',scale=480:-2", "-frames:v", "1", "-q:v", "5", "-f", "mjpeg", "-"],
        capture_output=True, check=True).stdout
    return base64.b64encode(picture).decode()


def vmaf(path, film):
    """How close the picture is to the film's, from 0 to 100, both at the size of a 1080p screen: the mean, and what
    nineteen of twenty frames are better than."""
    pipes, readers = [f"{path}.film.y4m", f"{path}.served.y4m"], []
    try:
        for source, pipe in zip((film, path), pipes):
            os.mkfifo(pipe)
            readers.append(subprocess.Popen([
                "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", source, "-map", "0:v:0", "-an",
                "-vf", "setpts=PTS-STARTPTS,fps=24,scale=1920:1080:flags=bicubic,format=yuv420p",
                "-frames:v", str(SECONDS * 24), "-f", "yuv4mpegpipe", pipe]))
        subprocess.run(["vmaf", "-q", "-r", pipes[0], "-d", pipes[1], "--json", "-o", f"{path}.json", "--threads", "4",
                        "--subsample", "12"], check=True, stdout=subprocess.DEVNULL, timeout=300)
        with open(f"{path}.json") as file:
            said = json.load(file)
        frames = sorted(frame["metrics"]["vmaf"] for frame in said["frames"] if "vmaf" in frame["metrics"])
        return said["pooled_metrics"]["vmaf"]["mean"], frames[len(frames) // 20]
    finally:
        for reader in readers:
            reader.kill()
            reader.wait()
        for leftover in (*pipes, f"{path}.json"):
            if os.path.exists(leftover):
                os.remove(leftover)
