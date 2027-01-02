# Adding a server

A server needs an adapter: one file that says how to start it, set it up, scan, browse
and play. Yours can be anything that runs in Docker, also a build that only you have.

1. **Begin**: `./bench new my-server --image my-server:dev --port 8080` writes
   `adapters/my-server.py`, with every method still to be written. Git ignores it.
2. **Describe its container**: `image`, `port`, `data` for the folders it writes to,
   `env`, and `docker_args` where it needs more. `internet = True` only where it
   doesn't work without, with the reason in `notes`.
3. **Write the methods.** [base.py](../msbench/servers/base.py) says what each has to do,
   and [msbench/servers](../msbench/servers) has five examples. A fork of one of those can
   begin with its class: `class MyServer(Jellyfin)`.
4. **Try it**: `./bench try my-server` asks each method once, on a library of 100 videos,
   and says what is wrong with its answer. It takes a few minutes. Look at the lines that
   begin with `look` yourself.
5. **Measure it**: `./bench run -p quick --servers my-server`, then beside others. The
   report's "What was sent" shows whether the client got what it asked for.

An image that is here already is used as it is, and never replaced by one of the same name
from elsewhere. To compare two builds, give each a name in `benchmark.toml`:

```toml
servers = ["my-server", "before"]

[server.before]
type = "my-server"
image = "my-server:1.4"
```

To add a server for everyone, move its file to `msbench/servers`, import its class as
`from .base import …` does in the others, and name it in `msbench/servers/__init__.py` and
in `benchmark.example.toml`. Only then can its results be shared with `./bench add`, as
nobody could check them otherwise.

## What keeps it fair

- `pages` asks the same of each server, as the server's own web app asks it: with its
  fields, but with the numbers below. A browser's developer tools show its requests.

  | Page | What is asked for | Left out |
  |---|---|---|
  | `home` | The libraries, and everything that the home page shows | What only other pages need |
  | `grid`, `grid_deep` | 100 movies by title | The library's filters and its other lists |
  | `detail` | A movie's details and files | Similar titles, extras, collections |
  | `episodes` | The episodes of a season | The season's own details, and what to watch next |
  | `search` | Movies and shows with a word, up to 50 | Other kinds, where it can leave them out |
  | posters | 300 pixels wide, or the next size that it makes | |
- `setup` turns off what isn't part of the work that is compared
  ([the list](METHODOLOGY.md#the-same-for-every-server)), and nothing else. Don't tune
  a server. What its makers ship is what people run. What can't be turned off stays on,
  with a line in `notes`. `./bench try` can't see whether a setting was taken, and some
  servers ignore one that they don't know: read it back in `setup` and fail if it isn't
  as you set it, or print it to `sys.stderr`, which ends up in
  `runs/try-<name>/logs/benchmark.txt`.
- `ready` is true only once the server does its work, not while it still says that it
  is loading.
- `count` and `busy` are asked many times during a scan: choose the cheapest requests
  that say it, but none that a server answers from a cache. One that keeps its
  statistics for 15 seconds seems that much slower.
- `unread` asks for a list, as opening a movie may have it read.
- `allow_load` lifts a limit to more than the tests ask for, such as 32 streams.
- `play` tells the server what the client plays, in the server's own words: H.264 up to
  1080p, AAC in stereo, no HDR. `stop` has to end its work: look for an FFmpeg that is
  left.
- `jump` is only for a server whose stream ends where its work does, and does what its
  own app does then.
- `remarks` says what has to be read with a figure, such as work that the server does
  ahead. Its keys are patterns of the figures' names in `summary.json`, such as
  `posters\.first`. The figure gets a `*`, and the words stand under its chart.
- `notes` says what a reader should know: a limit that was lifted, a default that was
  changed, work that it does in a scan and others don't, or a paid plan that it lacks.
  They are in every report. Write them about every server the same way, the one you
  like included.
