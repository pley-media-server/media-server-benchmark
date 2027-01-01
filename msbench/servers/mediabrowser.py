"""What Emby and Jellyfin have in common: Jellyfin began as Emby, and much of their APIs is still the same."""

import urllib.parse

from ..player import KINDS, Playback
from .base import PASSWORD, USER, Server


class MediaBrowser(Server):
    port = 8096
    scans_new_libraries = False
    prefix = ""
    grid_fields = poster_size = ""
    """As its web app asks for them."""
    stream_container = "ts"
    auth_header = ""
    auth_scheme = ""

    def _authorization(self, token=None):
        said = f'{self.auth_scheme} Client="Bench", Device="bench", DeviceId="bench-1", Version="1.0"'
        return said + (f', Token="{token}"' if token else "")

    def _wizard(self):
        post = self.http.post
        post(f"{self.prefix}/Startup/Configuration", {
            "UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en",
        })
        self.http.get(f"{self.prefix}/Startup/User")
        post(f"{self.prefix}/Startup/User", {"Name": USER, "Password": PASSWORD})
        post(f"{self.prefix}/Startup/RemoteAccess", {"EnableRemoteAccess": True, "EnableAutomaticPortMapping": False})
        post(f"{self.prefix}/Startup/Complete")
        self.login()

    def _encoding(self, **changes):
        path = f"{self.prefix}/System/Configuration/encoding"
        self.http.post(path, self.http.get(path) | changes)

    def version(self):
        return self.http.get(f"{self.prefix}/System/Info/Public")["Version"]

    def login(self):
        self.http.headers[self.auth_header] = self._authorization()
        answer = self.http.post(f"{self.prefix}/Users/AuthenticateByName", {"Username": USER, "Pw": PASSWORD})
        self.user = answer["User"]["Id"]
        self.http.headers[self.auth_header] = self._authorization(answer["AccessToken"])

    def _library_options(self, kind, path):
        types = ["Movie"] if kind == "movies" else ["Series", "Season", "Episode"]
        return {
            "EnableRealtimeMonitor": False, "EnableChapterImageExtraction": False, "SaveLocalMetadata": False,
            "PathInfos": [{"Path": path}], "MetadataSavers": [],
            "TypeOptions": [{
                "Type": type, "MetadataFetchers": [], "MetadataFetcherOrder": [],
                "ImageFetchers": [], "ImageFetcherOrder": [], "ImageOptions": [],
            } for type in types],
        }

    def _virtual_folders(self):
        return self.http.get(f"{self.prefix}/Library/VirtualFolders")

    def _id(self, name):
        return next(folder["ItemId"] for folder in self._virtual_folders() if folder["Name"] == name)

    def scan(self):
        self.http.post(f"{self.prefix}/Library/Refresh")

    def busy(self):
        tasks = self.http.get(f"{self.prefix}/ScheduledTasks")
        return any(task["State"] != "Idle" for task in tasks if task.get("Key") == "RefreshLibrary")

    def count(self):
        counts = self.http.get(f"{self.prefix}/Items/Counts")
        return counts["MovieCount"] + counts["EpisodeCount"]

    def unread(self, library, kind):
        items = self.http.get(self._items(
            IncludeItemTypes="Movie" if kind == "movies" else "Episode", ParentId=self._id(library), SortBy="SortName",
            Limit=100, Fields="MediaStreams",
        ))["Items"]
        return sum(not any(stream["Type"] == "Video" and stream.get("Codec") for stream in item.get("MediaStreams", []))
                   for item in items), len(items)

    def _items(self, **query):
        return f"{self.prefix}{self._items_path()}?" + urllib.parse.urlencode({
            "Recursive": "true", "Fields": "PrimaryImageAspectRatio", "ImageTypeLimit": 1, **query,
        })

    def _items_path(self):
        raise NotImplementedError

    def _home(self):
        """What its home page asks for, with the list of libraries."""
        raise NotImplementedError

    def _item_path(self, item):
        raise NotImplementedError

    def pages(self, movies, shows, searches):
        parent = self._id(movies)

        def grid(start):
            return self._items(
                IncludeItemTypes="Movie", ParentId=parent, SortBy="SortName", SortOrder="Ascending",
                EnableImageTypes="Primary,Backdrop,Banner,Thumb", Limit=100, StartIndex=start, Fields=self.grid_fields,
            )

        first = self.http.get(grid(0))
        items = first["Items"]
        seasons = self.http.get(self._items(IncludeItemTypes="Season", ParentId=self._id(shows), SortBy="SortName",
                                            Limit=100))["Items"] if shows else []
        return {
            "home": [self._home()],
            "grid": [[grid(0)]],
            "grid_deep": [[grid(int(first["TotalRecordCount"] * 0.8))]],
            "detail": [[f"{self.prefix}{self._item_path(item['Id'])}"] for item in items],
            "episodes": [[f"{self.prefix}/Shows/{season['SeriesId']}/Episodes?seasonId={season['Id']}&userId={self.user}"
                          "&Fields=PrimaryImageAspectRatio,Overview"] for season in seasons],
            "search": [[self._items(SearchTerm=word, IncludeItemTypes="Movie,Series", Limit=50)] for word in searches],
        }, [
            f"{self.prefix}/Items/{item['Id']}/Images/Primary?{self.poster_size}&tag={item['ImageTags']['Primary']}"
            for item in items if item.get("ImageTags", {}).get("Primary")
        ]

    def find(self, library, title):
        answer = self.http.get(self._items(IncludeItemTypes="Movie", ParentId=self._id(library), Limit=200))
        return next((item["Id"] for item in answer["Items"] if item["Name"].startswith(title)), None)

    def _profile(self, kind):
        wanted = KINDS[kind]
        bitrate = (wanted.kbps + 192) * 1000 if wanted.kbps else 200_000_000
        codecs = self._codec_profiles(wanted.height * 16 // 9 if wanted.kbps else None)
        return bitrate, {
            "MaxStreamingBitrate": bitrate, "MaxStaticBitrate": bitrate, "MusicStreamingTranscodingBitrate": 192_000,
            "DirectPlayProfiles": [
                {"Container": "mp4,m4v", "Type": "Video", "VideoCodec": "h264", "AudioCodec": "aac,mp3"},
            ],
            "TranscodingProfiles": [{
                "Container": self.stream_container, "Type": "Video", "VideoCodec": "h264", "AudioCodec": "aac,mp3",
                "Context": "Streaming", "Protocol": "hls", "MaxAudioChannels": "2", "MinSegments": "1",
                "BreakOnNonKeyFrames": True,
            }],
            "ContainerProfiles": [], "SubtitleProfiles": [{"Format": "vtt", "Method": "External"}],
            "CodecProfiles": codecs,
        }

    def _codec_profiles(self, width):
        # As the web apps of both have it: without it, Emby makes a simpler kind of H.264 than it does for a browser.
        conditions = [{"Condition": "EqualsAny", "Property": "VideoProfile", "Value": "high|main|baseline|constrained baseline",
                       "IsRequired": False}]
        if width:
            conditions.append({
                "Condition": "LessThanEqual", "Property": "Width", "Value": str(width), "IsRequired": False,
            })
        return [{"Type": "Video", "Codec": "h264", "Conditions": conditions}]

    def play(self, item, kind, start=0.0):
        playback = Playback(self.http)
        bitrate, profile = self._profile(kind)
        query = urllib.parse.urlencode({
            "UserId": self.user, "StartTimeTicks": int(start * 10_000_000), "IsPlayback": "true",
            "AutoOpenLiveStream": "true", "MaxStreamingBitrate": bitrate,
        })
        answer = playback.http.post(f"{self.prefix}/Items/{item}/PlaybackInfo?{query}", {"DeviceProfile": profile})
        source = answer["MediaSources"][0]
        playback.session = answer["PlaySessionId"]
        if source["SupportsDirectPlay"] and kind == "direct":
            container = source["Container"].split(",")[0]
            playback.direct = (f"{self.prefix}/Videos/{item}/stream.{container}?Static=true"
                               f"&MediaSourceId={source['Id']}&PlaySessionId={playback.session}")
            playback.said = {"method": "direct"}
        else:
            url = source["TranscodingUrl"]
            playback.url = url if url.startswith(self.prefix + "/") else self.prefix + url
            said = {name.lower(): value for name, value in
                    urllib.parse.parse_qsl(urllib.parse.urlsplit(playback.url).query)}
            playback.said = {"method": "hls", "reasons": said.get("transcodereasons")}
        return playback

    def stop(self, playback):
        playback.http.ask("DELETE", f"{self.prefix}/Videos/ActiveEncodings?DeviceId=bench-1"
                                    f"&PlaySessionId={playback.session}")
