import secrets
import uuid

from ..player import KINDS, Playback
from .base import PASSWORD, USER, Server

API = "/api/v2"


class Silo(Server):
    kind = "silo"
    name = "Silo"
    image = "ghcr.io/silo-server/silo-server:latest"
    port = 8080
    data = ("/config", "/tmp/silo-transcode")
    env = {"PORT": "8080", "JF_PORT": "8096", "PUID": "1000", "PGID": "1000", "ENABLE_REDIS": "true",
           "SECRET_KEY": secrets.token_urlsafe(48)}
    docker_args = ("--cap-add", "NET_ADMIN")
    remarks = {
        r"posters\.first": "posters are made ahead of time, during the scan and after it, instead of when they're first requested",
        r"scan\.(done|quiet|cpu)": "makes its posters in every size during the scan and after it, which others do when one is first requested",
    }
    notes = (
        "Silo's limit on requests is turned off, as it would refuse most of a load test.",
        "Silo makes its posters ahead of time, in every size that it needs, during the scan and after it. That's included in its scan's "
        "processor time, and it's why its posters are ready the first time they're requested.",
        "Silo's container has PostgreSQL and Redis in it, as its makers' setup does. Both are included in its memory and processor time.",
        "With fewer than 8 cores, Silo starts to play a transcode once two segments are ready. With 8 or more, it starts after one.",
        "Silo takes a picture out of each movie that has no poster, when it starts and every 15 minutes. Here, only the movies that are added later "
        "have none.",
        "When only the sound has to be converted, Silo's own app gets a single file instead of HLS. Here every server is asked for HLS.",
    )

    def __init__(self, host):
        super().__init__(host)
        self.scanning = {}

    def ready(self):
        return self.http.request("GET", f"{API}/playback/capabilities", timeout=2).status in (200, 401)

    def version(self):
        return self.http.get(f"{API}/system/info")["server_version"]

    def setup(self, code):
        self._use(self.http.post(f"{API}/auth/setup", {
            "username": USER, "password": PASSWORD, "email": "bench@example.invalid",
            "create_default_profile": True, "default_profile_name": USER,
        }))
        self._change("PUT", f"{API}/admin/settings", {"values": {"enable_transcode_throttle": "false"}})

    def login(self):
        self._use(self.http.post(f"{API}/auth/login", {"username": USER, "password": PASSWORD}))

    def _use(self, answer):
        self.http.headers["Authorization"] = f"Bearer {answer['access_token']}"
        self.profile = self.http.get(f"{API}/profiles")["items"][0]["id"]
        self.http.headers["X-Profile-Id"] = self.profile
        self.installation = self.http.get(f"{API}/playback/capabilities")["installation_id"]

    def allow_load(self):
        self._change("PATCH", f"{API}/admin/rate-limits/config", {"enabled": False})

    def _change(self, method, path, body):
        tag = self.http.request("GET", path).headers.get("ETag")
        self.http.ask(method, path, body, headers={"If-Match": tag} if tag else None)

    def add_library(self, name, kind, path):
        self.http.post(f"{API}/libraries", {
            "name": name, "type": "movies" if kind == "movies" else "series", "paths": [path],
            "realtime_monitoring": False, "trickplay_enabled": False, "trickplay_generate": False,
            "intro_detection_enabled": False, "chapter_thumbnails_enabled": False, "providers": {"levels": []},
        })

    def _libraries(self):
        return self.http.get(f"{API}/libraries")["items"]

    def scan(self):
        for library in self._libraries():
            self.scanning[library["id"]] = library.get("last_scanned_at")
            self.http.post(f"{API}/scan", {"library_id": str(library["id"])})

    def busy(self):
        # It says when a library's last scan ended: one that was asked for is over once that changes.
        return any(library.get("last_scanned_at") == self.scanning.get(library["id"]) for library in self._libraries())

    def count(self):
        # Not from its statistics, which it keeps for 15 seconds.
        return sum(self.http.get(f"{API}/catalog?type={kind}&limit=1")["total"] for kind in ("movie", "episode"))

    def unread(self, library, kind):
        items = self.http.get(f"{API}/catalog?library_id={self._id(library)}&limit=100&sort=title"
                              + ("" if kind == "movies" else "&type=episode"))["items"]
        return sum(not (item.get("overlay_summary") or {}).get("video_codec") for item in items), len(items)

    def _id(self, name):
        return next(library["id"] for library in self._libraries() if library["name"] == name)

    def _seasons(self, library):
        for show in self.http.get(f"{API}/catalog?library_id={self._id(library)}&limit=20&sort=title")["items"]:
            path = f"{API}/catalog/series/{show['content_id']}/seasons"
            yield from (f"{path}/{season['season_number']}/episodes" for season in self.http.get(path)["items"])

    def pages(self, movies, shows, searches):
        grid = f"{API}/catalog?library_id={self._id(movies)}&limit=100&sort=title&poster_width=300"
        first = self.http.get(grid)
        items = first["items"]
        return {
            # Three rows, as many as its web app fills before one scrolls.
            "home": [[f"{API}/libraries", f"{API}/home/layout?include_items=3&item_limit=20&poster_width=300"]],
            "grid": [[grid]],
            "grid_deep": [[f"{grid}&seek={int(first['total'] * 0.8)}"]],
            "detail": [[f"{API}/catalog/items/{item['content_id']}"] for item in items],
            "episodes": [[path] for path in self._seasons(shows)] if shows else [],
            "search": [[f"{API}/catalog?q={word}&limit=50&poster_width=300"] for word in searches],
        }, [item["poster_url"] for item in items if item.get("poster_url")]

    def find(self, library, title):
        items = self.http.get(f"{API}/catalog?library_id={self._id(library)}&limit=100")["items"]
        return next((item["content_id"] for item in items if item["title"].startswith(title)), None)

    def play(self, item, kind, start=0.0):
        playback, wanted = Playback(self.http), KINDS[kind]
        watch = playback.http.get(f"{API}/watch/{item}")
        file = (watch.get("files") or watch.get("versions"))[0]
        subtitles = {
            "embedded_text": True, "sidecar_text": True, "ass_styling": False,
            "embedded_bitmap": False, "sidecar_bitmap": False, "font_attachments": False,
        }

        def delivery(container):
            return {
                "enabled": True, "supported_on_device": True, "containers": [container], "video_codecs": ["h264"],
                "audio_decode_codecs": ["aac"], "audio_passthrough_codecs": [], "max_channels": 2, "subtitles": subtitles,
                "features": [], "auth_header_refresh": False, "validated_claims": [], "transformations": [],
            }

        body = {
            "protocol_version": 3, "installation_id": self.installation, "client_features": [],
            "file_id": str(file.get("file_id") or file["id"]), "profile_id": self.profile,
            "playback_attempt_id": f"bench-{uuid.uuid4().hex}",
            "quality_preference": {720: "720p-high", 1080: "1080p-high"}[wanted.height] if wanted.kbps else "auto",
            "subtitle_fidelity_preference": "compatible",
            "client_capabilities": {
                "video_evidence": "declared", "audio_evidence": "declared", "codecs_video": ["h264"],
                "codecs_video_hardware": ["h264"], "codecs_audio": ["aac"], "containers": ["mp4", "fmp4"],
                "max_resolution": "1080p", "hdr": False,
            },
            "client_playback_context": {
                "protocol_version": 3, "form_factor": "desktop", "app_version": "bench",
                "device": {"platform": "web", "model": "bench"}, "output": {},
                "deliveries": {"hls": delivery("hls"), "original_http": delivery("mp4")},
            },
        }
        if start:
            body["start_position"] = start
        self._follow(playback, body, playback.http.post(f"{API}/playback/start", body))
        return playback

    def _follow(self, playback, body, answer):
        if answer.get("outcome") != "playable":
            raise RuntimeError(f"Silo says it can't play this: {answer.get('outcome')} {answer.get('reason')}")
        plan = answer["playback_plan"]
        playback.session, playback.asked, playback.plan = answer["session_id"], body, plan
        playback.said = {"method": plan["delivery"], "reasons": plan.get("decision_reason")}
        playback.offset = plan["timeline"].get("stream_origin_seconds", 0)
        if plan["delivery"] == "original_http":
            playback.direct = plan["stream"]["url"]
        else:
            playback.url = plan["stream"]["url"]

    def jump(self, playback, seconds):
        body, plan = playback.asked, playback.plan
        shared = ("installation_id", "protocol_version", "client_features", "playback_attempt_id", "quality_preference",
                  "client_capabilities", "client_playback_context")
        self._follow(playback, body, playback.http.post(f"{API}/playback/{playback.session}/replan", {
            **{name: body[name] for name in shared}, "operation": "seek_reanchor", "replan_request_id": str(uuid.uuid4()),
            "failed_plan_id": plan["plan_id"], "plan_attempt_id": str(uuid.uuid4()),
            "plan_attempt_key": plan["plan_attempt_key"], "attempted_plan_keys": [], "attempt_count": 1,
            "position_seconds": seconds, "selected_tracks": plan["selected_tracks"],
        }))
        playback.load_playlist()
        playback.wait_for_segment(0)
        return True

    def stop(self, playback):
        playback.http.ask("DELETE", f"{API}/playback/{playback.session}", {
            "installation_id": self.installation, "stop_id": str(uuid.uuid4()), "sequence": 1, "position": 1,
        })
