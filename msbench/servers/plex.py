import time
import urllib.parse
import uuid

from ..player import KINDS, Playback
from .base import Server

TRANSCODE = "/video/:/transcode/universal"
OFF = {
    "sendCrashReports": 0, "ScheduledLibraryUpdatesEnabled": 0,
    "GenerateBIFBehavior": "never", "GenerateChapterThumbBehavior": "never", "GenerateIntroMarkerBehavior": "never",
    "GenerateCreditsMarkerBehavior": "never", "LoudnessAnalysisBehavior": "never", "GenerateAdMarkerBehavior": "never",
    "GenerateVADBehavior": "never",
    # How many seconds ahead of the viewer it slows down: there is no way to say never.
    "TranscoderThrottleBuffer": 86400,
}


class Plex(Server):
    kind = "plex"
    name = "Plex"
    image = "plexinc/pms-docker:latest"
    port = 32400
    data = ("/config", "/transcode")
    # Without an account: the benchmark's network is let in as it is.
    env = {
        "ALLOWED_NETWORKS": "172.16.0.0/12,192.168.0.0/16,10.0.0.0/8",
        "PLEX_UID": "1000", "PLEX_GID": "1000",
    }
    logs = "/config/Library/Application Support/Plex Media Server/Logs"
    internet = True
    no_hdr = "HDR conversion isn't available without Plex Pass"
    notes = (
        "Plex reaches the internet, the others don't: it downloads the codecs it reads and transcodes with. The small first "
        "library has it do that before anything is timed.",
        "Plex takes pictures out of every video during its scan, which is most of its scan's time: three of an episode that it "
        "doesn't know from online, as all are here, and one of those it does. No setting was found that turns it off. So its scan "
        "of a library that it can look up may take less time than here, before what it then downloads.",
        "Plex works on one movie at a time in a scan, and keeps its own copies of the posters that lie beside the videos.",
        "Plex is tested without an account, and so without Plex Pass, which converting HDR colors takes. Without it, its 4K "
        "HDR streams are made 1080p and stay HDR, which is less work.",
        "Plex goes on working after it sent a file, with one core and for longer the more that was. It is in its processor time "
        "for each GB, and the next test waits for its end.",
        "Plex's own app plays DASH where it can. Every server is asked for HLS here, which Plex makes in longer pieces.",
    )

    def __init__(self, host):
        super().__init__(host)
        self.http.headers = {
            "Accept": "application/json", "X-Plex-Client-Identifier": "bench-1", "X-Plex-Product": "Plex Web",
            "X-Plex-Version": "4.150.0", "X-Plex-Platform": "Chrome", "X-Plex-Platform-Version": "130.0",
            "X-Plex-Device": "Linux", "X-Plex-Device-Name": "bench",
        }

    def _container(self, path):
        return self.http.get(path)["MediaContainer"]

    def ready(self):
        return self.http.request("GET", "/library/sections", timeout=2).status == 200

    def version(self):
        return self._container("/identity")["version"]

    def setup(self, code):
        # Its nightly work, from 2 to 5 in the container's time, is put as far from now as it goes.
        hour = time.gmtime().tm_hour
        nights = {"ButlerStartHour": (hour + 12) % 24, "ButlerEndHour": (hour + 15) % 24}
        for name, value in {**OFF, **nights}.items():
            # One at a time: an unknown one is refused, and would take the others with it.
            self.http.ask("PUT", "/:/prefs?" + urllib.parse.urlencode({name: value}))

    def login(self):
        pass

    def add_library(self, name, kind, path):
        movies = kind == "movies"
        self.http.post("/library/sections?" + urllib.parse.urlencode({
            "name": name, "type": "movie" if movies else "show", "agent": "tv.plex.agents.none",
            "scanner": "Plex Movie" if movies else "Plex TV Series", "language": "en-US", "location": path,
        }))

    def _sections(self):
        return self._container("/library/sections").get("Directory", [])

    def scan(self):
        self.http.get("/library/sections/all/refresh")

    def busy(self):
        return any(section["refreshing"] for section in self._sections()) or bool(
            self._container("/activities").get("Activity"))

    def count(self):
        def size(section):
            type = 1 if section["type"] == "movie" else 4
            return self._container(f"/library/sections/{section['key']}/all?type={type}"
                                   "&X-Plex-Container-Start=0&X-Plex-Container-Size=0").get("totalSize", 0)
        return sum(map(size, self._sections()))

    def unread(self, library, kind):
        items = self._container(f"/library/sections/{self._id(library)}/all?type={1 if kind == 'movies' else 4}"
                                "&sort=titleSort&X-Plex-Container-Start=0&X-Plex-Container-Size=100").get("Metadata", [])
        return sum(not item.get("Media", [{}])[0].get("videoCodec") for item in items), len(items)

    def _id(self, name):
        return next(section["key"] for section in self._sections() if section["title"] == name)

    def pages(self, movies, shows, searches):
        grid = (f"/library/sections/{self._id(movies)}/all?type=1&sort=titleSort&includeCollections=1"
                "&includeExternalMedia=1&X-Plex-Container-Size=100&X-Plex-Container-Start=")
        first = self._container(f"{grid}0")
        items = first["Metadata"]
        seasons = self._container(f"/library/sections/{self._id(shows)}/all?type=3&X-Plex-Container-Start=0"
                                  "&X-Plex-Container-Size=100").get("Metadata", []) if shows else []
        return {
            "home": [["/library/sections", "/hubs?count=20&excludeFields=summary"]],
            "grid": [[f"{grid}0"]],
            "grid_deep": [[f"{grid}{int(first['totalSize'] * 0.8)}"]],
            "detail": [[f"/library/metadata/{item['ratingKey']}?includeChapters=1&includeMarkers=1"] for item in items],
            "episodes": [[f"/library/metadata/{season['ratingKey']}/children"] for season in seasons],
            "search": [[f"/hubs/search?query={word}&limit=50"] for word in searches],
        }, [
            f"/photo/:/transcode?width=300&height=450&minSize=1&upscale=1&url={urllib.parse.quote(item['thumb'], safe='')}"
            for item in items if item.get("thumb")
        ]

    def find(self, library, title):
        items = self._container(f"/library/sections/{self._id(library)}/all?type=1").get("Metadata", [])
        return next((item["ratingKey"] for item in items if item["title"].startswith(title)), None)

    def play(self, item, kind, start=0.0):
        playback, wanted = Playback(self.http, f"bench{uuid.uuid4().hex[:16]}"), KINDS[kind]
        # Each playback is a player of its own, or a second one would end the first.
        playback.http.headers |= {
            "X-Plex-Session-Identifier": playback.session, "X-Plex-Client-Identifier": playback.session,
        }
        query = {
            "hasMDE": 1, "path": f"/library/metadata/{item}", "mediaIndex": 0, "partIndex": 0, "protocol": "hls",
            "fastSeek": 1, "directPlay": int(kind == "direct"), "directStream": int(not wanted.kbps),
            "directStreamAudio": 1, "subtitles": "none", "subtitleSize": 100, "audioBoost": 100, "location": "lan",
            "addDebugOverlay": 0, "autoAdjustQuality": 0, "mediaBufferSize": 102400, "session": playback.session,
            "offset": start, "copyts": 1, "X-Plex-Client-Profile-Name": "generic",
            "X-Plex-Client-Profile-Extra": "+".join((
                "add-transcode-target(type=videoProfile&context=streaming&protocol=hls&container=mpegts"
                "&videoCodec=h264&audioCodec=aac&replace=true)",
                "add-direct-play-profile(type=videoProfile&container=mp4&videoCodec=h264&audioCodec=aac)",
                "add-limitation(scope=videoAudioCodec&scopeName=aac&type=upperBound&name=audio.channels&value=2)",
            )),
        }
        if wanted.kbps:
            query |= {
                "maxVideoBitrate": wanted.kbps, "videoBitrate": wanted.kbps, "videoQuality": 100,
                "videoResolution": f"{wanted.height * 16 // 9}x{wanted.height}",
            }
        query = urllib.parse.urlencode(query)
        answer = playback.http.get(f"{TRANSCODE}/decision?{query}")["MediaContainer"]
        media = answer.get("Metadata", [{}])[0].get("Media", [{}])[0]
        part = media.get("Part", [{}])[0]
        playback.said = {
            "method": part.get("decision"),
            "reasons": answer.get("generalDecisionText") or answer.get("transcodeDecisionText"),
        }
        if part.get("decision") == "directplay":
            playback.direct = part["key"]
        else:
            playback.url = f"{TRANSCODE}/start.m3u8?{query}"
        return playback

    def stop(self, playback):
        # A film that is sent as it is has no transcode session to stop.
        playback.http.request("GET", f"{TRANSCODE}/stop?session={playback.session}")
