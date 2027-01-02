"""What the benchmark asks of a server."""

from ..http import Http

USER = "bench"
PASSWORD = "bench-Passw0rd!"


class Server:
    kind = ""
    name = ""
    image = ""
    port = 0
    data = ("/config",)
    """Folders the server keeps its data in, each on a new volume."""
    env = {}
    docker_args = ()
    internet = False
    """Whether it has to reach the internet to work at all. What it reaches there is said in `notes`."""
    scans_new_libraries = True
    """Whether a library is scanned as soon as it is added, without being asked."""
    setup_code = None
    """A pattern that finds the code its setup asks for in the log, where it asks for one."""
    logs = None
    """The folder of its own log files, where it keeps more there than it prints."""
    own = False
    """Whether it is the tester's own, from the folder adapters/, and didn't come with the benchmark."""
    no_hdr = "HDR conversion isn't available"
    """What the results say of 4K HDR that it didn't convert."""
    remarks = {}
    """What to read with a figure, by a pattern for its measure. It is right, and can be compared, but not without knowing this: that the
    server did the work for it at another time, for one."""
    notes = ()
    """What a reader of the results should know of how this server was set up."""

    def __init__(self, host):
        self.http = Http(host, self.port)

    # Setting up

    def ready(self):
        """Whether it answers as a server that is done starting."""
        raise NotImplementedError

    def version(self):
        raise NotImplementedError

    def setup(self, code):
        """Goes through the first start: an administrator, and the settings that make the work the same for all."""
        raise NotImplementedError

    def login(self):
        raise NotImplementedError

    def allow_load(self):
        """Lifts limits on requests and streams that would measure the limit instead of the server."""

    # Libraries

    def add_library(self, name, kind, path):
        """Adds a library of "movies" or "shows"."""
        raise NotImplementedError

    def scan(self):
        """Starts a scan of every library."""
        raise NotImplementedError

    def busy(self):
        """Whether a scan is going."""
        raise NotImplementedError

    def count(self):
        """How many movies and episodes it has."""
        raise NotImplementedError

    def unread(self, library, kind):
        """Of the first 100 "movies" by title, or as many episodes of "shows": how many it knows nothing of that only
        reading the file says, such as its codec, and how many were looked at. Those it has listed without reading them.
        Asked of a list, as opening a movie could be what has it read."""
        raise NotImplementedError

    # Browsing

    def pages(self, movies, shows, searches):
        """What its pages are made of: {"home", "grid", "grid_deep", "detail", "episodes", "search": pages}, and posters'
        paths. `pages` are several of that kind, such as 60 movies, so that each is opened for the first time. Each
        is a list of paths, asked for as its web app does: the first alone, and the others at once after it.

        docs/ADDING_A_SERVER.md has what belongs to each. A grid is 100 movies by title; the deep one starts at 80% of the
        library. `movies` and `shows` are libraries'
        names, and `shows` can be `None`. `searches` are words."""
        raise NotImplementedError

    def find(self, library, title):
        """The id of the movie whose title starts like that, or `None`."""
        raise NotImplementedError

    # Playing

    def jump(self, playback, seconds):
        """Has a stream that ends before `seconds` go on from there, where its own app does that without starting a new
        playback. Whether it did."""
        return False

    def play(self, item, kind, start=0.0):
        """Starts a playback of `item` and returns it: a `Playback` with its `direct` or its `url`. Each is a player of its
        own, as several go on at once."""
        raise NotImplementedError

    def stop(self, playback):
        raise NotImplementedError
