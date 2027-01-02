<p align="center">
  <img src="docs/images/banner.svg" alt="MSB, Media Server Benchmark: a framework for benchmarking media servers" width="100%">
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#tests">Tests</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#your-own-server">Your Own Server</a> ·
  <a href="docs/METHODOLOGY.md">Methodology</a> ·
  <a href="https://pley-media-server.github.io/media-server-benchmark/">Results</a>
</p>

**How fast is your media server?** MSB scans a library, opens pages, plays movies and
transcodes them, then shows you what happened in one report with charts and tables. Test
one server or compare several, on your own computer.

## Quick Start

You'll need [Docker](https://docs.docker.com/get-docker/) and Python 3.11 or newer.

```sh
git clone https://github.com/pley-media-server/media-server-benchmark
cd media-server-benchmark

./bench doctor          # is everything ready?
./bench run -p quick    # test all five servers
```

When it's done, open `runs/<date>/report.html`.

| Command | Library | Rounds | Time |
|---|---|---|---|
| `./bench run -p quick` | 500 videos | 1 | about half an hour |
| `./bench run` | 2,000 videos | 3 | a few hours |
| `./bench run -p large` | 20,000 videos | 3 | most of a day |

> [!TIP]
> Quick is great for a first look. For numbers you'd share, do a full run with other
> programs closed and at least 6 cores for Docker.

MSB is made for Linux, macOS and Windows (with WSL). So far it's only been run on a Mac
with Apple silicon, so if something's off on yours, please open an issue.

## Tests

| Test | What's measured |
|---|---|
| `startup` | How soon a server answers, and how soon it can play |
| `library` | Scanning a new library, scanning it again, and adding movies |
| `browsing` | Home, library pages, search and posters, for one person and for many |
| `playback` | The wait to start, skip ahead or resume |
| `streaming` | Several people watching at once |
| `transcoding` | Converting 1080p and 4K HDR: speed, processor use and picture quality |
| `idle` | What a server uses when nobody's watching |

Processor, memory and disk use are measured along the way. Hardware transcoding, music,
Live TV and the apps aren't covered
([see the full list](docs/METHODOLOGY.md#what-isnt-measured)).

## Methodology

<p align="center">
  <img src="docs/images/how.svg" alt="Each server in turn gets the same library and movies, the same cores and the same memory. A load generator on cores of its own plays to one client, and writes the report." width="100%">
</p>

- **Same conditions.** Each server runs alone, with the same movies, cores and memory.
- **Fresh starts.** Every round begins with a clean install, in a different order.
- **Checked output.** MSB looks at what each server really sent. If it isn't what was
  asked for, the report says so.
- **Nothing hidden.** Each report has the command that repeats it, the benchmark's
  version and commit, every server's version, all settings and the caveats of every test.

[The methodology](docs/METHODOLOGY.md) has all the details.

## Configuration

MSB knows Emby, Jellyfin, Plex, Pley and Silo. Pick the servers and tests you want:

```sh
./bench list                                    # what can I choose from?
./bench run --servers jellyfin,plex             # only these servers
./bench run --tests playback,transcoding        # only these tests
./bench run --tests library.scan,playback.hdr   # only parts of them
./bench run --videos 10000 --rounds 1           # a bigger library, once
```

For anything more, copy the settings you want to change from
[`benchmark.example.toml`](benchmark.example.toml) into a file named `benchmark.toml`.
You can:

- test with your own library, which is only ever read
- change how many cores and how much memory each server gets
- compare two versions of the same server
- choose what kinds of files a library is made of

`./bench clean` shows what MSB left in Docker and removes it once you agree.

## Your Own Server

Building a media server? MSB can test it too, as long as it runs in Docker. Ask a coding
agent, such as Claude Code or Codex, from this folder:

```text
Benchmark my media server. Its code is in ~/code/my-server.
Follow "Benchmarking somebody's own server" in AGENTS.md.
```

Or do it yourself:

```sh
./bench new my-server --image my-server:dev --port 8080   # writes adapters/my-server.py
./bench try my-server                                     # checks each step as you write it
./bench run --servers my-server,jellyfin                  # measures it
```

Your adapter stays on your computer: git ignores it.
[Here's what it needs](docs/ADDING_A_SERVER.md).

## Results

[See what's been measured so far](https://pley-media-server.github.io/media-server-benchmark/).
Turn servers on and off there, and the charts rescale to the ones you keep. The address
remembers your choice, so you can share just that comparison.

To add your own:

```sh
./bench add runs/<date> --note "A small home server with a slow disk"
```

It makes a page with charts and tables, and leaves out the server logs and your folder
names. Have a look through it, then open a pull request. Once it's merged, it's on the
website too.

`./bench site` makes that website from everything in [`results`](results). In a fork, turn on
GitHub Pages with GitHub Actions as its source, and yours has one of its own.

## Contributing

- **Is a server treated unfairly?** Please open an issue, above all if you work on it.
  Everything that's changed for a server is in one short file in
  [`msbench/servers`](msbench/servers).
- **Is a server missing?** [Adding one](docs/ADDING_A_SERVER.md) takes one file.
- **Using a coding agent?** [AGENTS.md](AGENTS.md) tells it how everything works.

Run the tests with `python3 -m unittest discover -s tests`. They don't need Docker.

## License

[GNU AGPL, version 3 only](LICENSE) (`AGPL-3.0-only`). The logo is made from Pley's, the
website's night sky is from Pley's website, and neither is under that license. The fonts
are under the [SIL Open Font License](msbench/web/OFL.txt). The test movies are from
[Tears of Steel](https://mango.blender.org) and
[Big Buck Bunny](https://peach.blender.org), © Blender Foundation,
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Each server has its own license.
