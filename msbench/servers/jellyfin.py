import urllib.parse

from .mediabrowser import MediaBrowser


class Jellyfin(MediaBrowser):
    kind = "jellyfin"
    name = "Jellyfin"
    image = "jellyfin/jellyfin:latest"
    data = ("/config", "/cache")
    auth_header = "Authorization"
    auth_scheme = "MediaBrowser"
    grid_fields = "PrimaryImageAspectRatio,MediaSourceCount"
    poster_size = "fillHeight=450&fillWidth=300&quality=96"
    # As its web app has it in Chrome.
    stream_container = "mp4"
    logs = "/config/log"
    remarks = {r"scan\.(done|quiet|cpu)": "reads as many files at once as there are cores, minus 3, so one at a time with 4 cores. It also makes a blurred preview of each poster"}
    notes = (
        "Jellyfin reads as many files at once as it has cores, minus 3. With the 4 cores that servers get by default, that's one at a time. With "
        "more cores, it reads more.",
        "Converting HDR colors on the processor is off in Jellyfin by default. It's turned on here.",
        "When you skip or resume, Jellyfin can start its transcode twice: first from the beginning, as players need a stream's first segment before "
        "any other, and then from the right place.",
        "Jellyfin makes a small blurred preview of each poster during the scan. No setting turns that off.",
    )

    def ready(self):
        # While it starts, a smaller server answers in its place, its health address included.
        return self.http.request("GET", "/Branding/Configuration", timeout=2).status == 200

    def setup(self, code):
        self._wizard()
        self._encoding(EnableTonemapping=True, EnableThrottling=False)

    def add_library(self, name, kind, path):
        query = urllib.parse.urlencode({
            "name": name, "collectionType": "movies" if kind == "movies" else "tvshows", "refreshLibrary": "false",
        })
        options = self._library_options(kind, path) | {
            "Enabled": True, "EnableTrickplayImageExtraction": False, "EnableInternetProviders": False,
        }
        self.http.post(f"/Library/VirtualFolders?{query}", {"LibraryOptions": options}, timeout=300)

    def _items_path(self):
        return "/Items"

    def _items(self, **query):
        return super()._items(userId=self.user, **query)

    def _home(self):
        user, images = f"userId={self.user}", "&imageTypeLimit=1&enableImageTypes=Primary,Backdrop,Thumb"
        views = self.http.get(f"/UserViews?{user}")["Items"]
        resume = f"/UserItems/Resume?{user}&limit=12&fields=PrimaryImageAspectRatio&enableTotalRecordCount=false{images}"
        return [
            f"/UserViews?{user}",
            *(f"{resume}&mediaTypes={kind}" for kind in ("Video", "Audio", "Book")),
            f"/Shows/NextUp?{user}&limit=24&fields=PrimaryImageAspectRatio,DateCreated,Path,MediaSourceCount"
            f"&enableTotalRecordCount=false{images}",
            *(f"/Items/Latest?{user}&limit=16&fields=PrimaryImageAspectRatio,Path&parentId={view['Id']}{images}"
              for view in views),
        ]

    def _item_path(self, item):
        return f"/Items/{item}?userId={self.user}"

    def _codec_profiles(self, width):
        # It converts HDR for a client that says it has none.
        sdr = {"Condition": "EqualsAny", "Property": "VideoRangeType", "Value": "SDR", "IsRequired": False}
        profiles = super()._codec_profiles(width)
        profiles[0]["Conditions"].append(sdr)
        return profiles
