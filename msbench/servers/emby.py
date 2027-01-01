from .mediabrowser import MediaBrowser


class Emby(MediaBrowser):
    kind = "emby"
    name = "Emby"
    image = "emby/embyserver:latest"
    prefix = "/emby"
    auth_header = "X-Emby-Authorization"
    auth_scheme = "Emby"
    grid_fields = "BasicSyncInfo,CanDelete,PrimaryImageAspectRatio,ProductionYear,Status,EndDate,CriticRating"
    poster_size = "maxWidth=300&maxHeight=450&quality=90"
    logs = "/config/logs"
    no_hdr = "HDR conversion isn't available without Emby Premiere"
    notes = (
        "Emby is tested without Emby Premiere, which converting HDR colors takes. Without it, its 4K HDR streams are made "
        "1080p and stay HDR, which is less work.",
        "Converting HDR colors in software is off in Emby until someone turns it on. It is on here.",
        "When two films begin to be transcoded in the same instant soon after Emby started, both can fail for good. Each "
        "film is played once before several are played at once, and for the pages that are opened meanwhile they begin in turn. "
        "That is so for all servers.",
    )

    def ready(self):
        return self.http.request("GET", "/emby/System/Info/Public", timeout=2).status == 200

    def setup(self, code):
        self._wizard()
        self._encoding(EnableSoftwareToneMapping=True, EnableThrottling=False)

    def add_library(self, name, kind, path):
        options = self._library_options(kind, path) | {
            "EnableMarkerDetection": False, "ThumbnailImagesIntervalSeconds": -1,
        }
        self.http.post("/emby/Library/VirtualFolders", {
            "Name": name, "CollectionType": "movies" if kind == "movies" else "tvshows", "RefreshLibrary": False,
            "Paths": [path], "LibraryOptions": options,
        }, timeout=300)

    def _items_path(self):
        return f"/Users/{self.user}/Items"

    def _home(self):
        sections = f"/emby/Users/{self.user}"
        return [f"{sections}/HomeSections", f"{sections}/Views", *(
            f"{sections}/Sections/{section['Id']}/Items?Limit=16&Fields=PrimaryImageAspectRatio,ProductionYear"
            for section in self.http.get(f"{sections}/HomeSections") if section["SectionType"] != "onnow")]

    def _item_path(self, item):
        return f"/Users/{self.user}/Items/{item}"
