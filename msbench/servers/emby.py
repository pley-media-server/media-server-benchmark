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
        "Emby needs Emby Premiere to convert HDR colors, and it's tested without. The setting for it is turned on here, but its 4K HDR streams "
        "are only made smaller and stay HDR, which is less work.",
        "If two transcodes start at the same instant soon after Emby does, both can fail for good. So each server plays every movie once before "
        "it plays several at a time, and the two movies that run while pages are opened start one after the other.",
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
