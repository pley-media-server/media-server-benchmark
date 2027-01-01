from ..player import KINDS, Playback
from .base import PASSWORD, USER, Server


class Pley(Server):
    kind = "pley"
    name = "Pley"
    image = "ghcr.io/pley-media-server/pley:latest"
    port = 7539
    setup_code = r"setup code is ([A-Z0-9-]+)"
    notes = (
        "Pley's limit of 4 transcodes at once is raised to 32.",
        "Pley keeps the streams that it makes in memory as long as it slows them down once they are two minutes ahead. That is "
        "off here, so they are on its disk, as the other servers' are.",
        "Pley begins a transcode with faster encoder settings than it goes on with once it is ahead of its viewer. Its speed, "
        "its picture and its bitrate are all of a stream from its start.",
        "Opening a movie's page has Pley read the start of its file and look for its keyframes, in case it is played. That work is "
        "in what the page takes. The playback tests don't open the page first.",
        "Pley looks for shows online, which can't be turned off. Without the internet, as here, that fails at once.",
    )

    def ready(self):
        return self.http.request("GET", "/api/health", timeout=2).status == 200

    def version(self):
        return self.http.get("/api/server")["version"]

    def setup(self, code):
        self._use(self.http.post("/api/setup", {"username": USER, "password": PASSWORD, "setup_code": code})["token"])
        self.http.put("/api/settings", {
            "detect_markers": False, "seek_previews": False, "previews_in_background": False,
            "music_metadata": False, "book_metadata": False, "watch_libraries": False, "throttle_transcodes": False,
        })

    def login(self):
        self._use(self.http.post("/api/auth/login", {"username": USER, "password": PASSWORD})["token"])

    def _use(self, token):
        self.http.headers["Authorization"] = f"Bearer {token}"

    def allow_load(self):
        self.http.put("/api/settings", {"max_video_transcodes": 32, "max_transcodes": 32})

    def add_library(self, name, kind, path):
        self.http.post("/api/libraries", {"name": name, "kind": kind, "paths": [path]})

    def _libraries(self):
        return self.http.get("/api/libraries")

    def scan(self):
        self.http.post("/api/libraries/scan")

    def busy(self):
        return any(library["scanning"] for library in self._libraries())

    def count(self):
        count = 0
        for library in self._libraries():
            if library["kind"] == "movies":
                count += library["item_count"]
            elif library["scanning"]:
                # Shows are given their episode counts as the scan ends: until then, the scan's own count.
                scans = self.http.get("/api/activity")["scans"]
                count += sum(
                    min(scan["processed"], scan["total"] - 1)
                    for scan in scans
                    if scan["library_id"] == library["id"] and scan["total"] and scan["phase"] == "probing"
                )
            else:
                count += sum(item.get("leaf_count") or 0 for item in self._items(library["id"]))
        return count

    def _items(self, library):
        offset, page = 0, 500
        while True:
            items = self.http.get(f"/api/libraries/{library}/items?limit={page}&offset={offset}")["items"]
            yield from items
            offset += page
            if len(items) < page:
                return

    def unread(self, library, kind):
        items = self.http.get(f"/api/libraries/{self._id(library)}/items?limit=100")["items"]
        if kind == "movies":
            return sum(not (item.get("media") or {}).get("video_codec") for item in items), len(items)
        # Its lists of episodes have no codecs. They have how long each is, which also only reading it says.
        episodes = [episode for season in self._seasons(items[:4]) for episode in self._children(season)][:100]
        return sum(not episode.get("duration_ms") for episode in episodes), len(episodes)

    def _children(self, item):
        return self.http.get(f"/api/items/{item['id']}/children")["items"]

    def _seasons(self, shows):
        return [season for show in shows for season in self._children(show)]

    def _id(self, name):
        return next(library["id"] for library in self._libraries() if library["name"] == name)

    def pages(self, movies, shows, searches):
        grid = f"/api/libraries/{self._id(movies)}/items?limit=100"
        first = self.http.get(grid)
        items = first["items"]
        seasons = self._seasons(self.http.get(f"/api/libraries/{self._id(shows)}/items?limit=20")["items"]) if shows else []
        return {
            "home": [["/api/libraries", "/api/hubs/home"]],
            "grid": [[grid]],
            "grid_deep": [[f"{grid}&offset={int(first['total'] * 0.8)}"]],
            "detail": [[f"/api/items/{item['id']}"] for item in items],
            "episodes": [[f"/api/items/{season['id']}/children"] for season in seasons],
            "search": [[f"/api/search?q={word}&limit=50"] for word in searches],
        }, [f"{item['poster_url']}&w=300" for item in items if item.get("poster_url")]

    def find(self, library, title):
        return next((item["id"] for item in self._items(self._id(library)) if item["title"].startswith(title)), None)

    def play(self, item, kind, start=0.0):
        playback, wanted = Playback(self.http), KINDS[kind]
        body = {
            "item_id": item, "client_id": f"bench-{id(playback)}", "start_ms": int(start * 1000),
            "caps": {"containers": ["mp4", "m4v"], "video_codecs": ["h264"], "audio_codecs": ["aac", "mp3"]},
        }
        if wanted.kbps:
            body |= {"max_bitrate": wanted.kbps, "max_height": wanted.height}
        answer = playback.http.post("/api/playback", body)
        playback.session = answer["session_id"]
        playback.said = {"method": answer["method"], "reasons": answer["reasons"]}
        if answer["hls"]:
            playback.url = answer["url"]
        else:
            playback.direct = answer["url"]
        return playback

    def stop(self, playback):
        playback.http.ask("DELETE", f"/api/playback/{playback.session}")
