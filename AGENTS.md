# Instructions for coding agents

This repository measures Emby, Jellyfin, Plex, Pley and Silo on one computer, the same
way for each. It is worth something only as long as it is fair, so that comes before
everything else here.

## Where things are

| | |
|---|---|
| `bench` | The command: `doctor`, `list`, `run`, `report`, `add`, `site`, `new`, `try`, `clean` |
| `msbench/run.py` | A run: which server, when, with what limits |
| `msbench/tests.py` | The tests to choose from, and what each needs |
| `msbench/steps.py` | What is done to a server and timed, in the load generator's container |
| `msbench/servers/` | One class for each server: its container, settings and requests |
| `adapters/` | The same for somebody's own server. Git ignores it |
| `msbench/trial.py` | `./bench try`: whether such a class does all it has to |
| `msbench/pace.py` | Whether something else slows the computer down |
| `msbench/player.py` | The client that plays from all of them |
| `msbench/media.py` | Makes the films and the libraries |
| `msbench/measures.py` | The name, unit and meaning of every figure |
| `msbench/method.py` | How each test works and its caveats, in words, for the reports and the docs |
| `msbench/results.py`, `page.py`, `sheet.py`, `charts.py` | The reports |
| `msbench/share.py` | `./bench add` |
| `msbench/site.py` | `./bench site`: the website of all shared results, which `.github/workflows/pages.yml` puts on GitHub Pages |
| `msbench/web/` | The look, scripts, fonts and pictures of the website and the reports |
| `runs/` | What you measure. Git ignores it |
| `results/` | Results that people shared |

Read [docs/METHODOLOGY.md](docs/METHODOLOGY.md) before you change a test, and
[docs/ADDING_A_SERVER.md](docs/ADDING_A_SERVER.md) before you touch a server's class.

## Benchmarking somebody's own server

When someone asks you to benchmark a media server of theirs, this is the way:

1. **Learn how it works.** Read its source or its API's docs: its Docker image or how to
   build one, its port, its first start, how a scan is begun and followed, which requests
   its web app makes for each page, and how a client that plays only H.264 and AAC starts
   a film. Compare the version of the source with the image's: one can be older than the
   other. If it has no image, write a Dockerfile in its repository, not here, and ask
   first.
2. **`./bench doctor`**, then `./bench new <name> --image <image> --port <port>`.
3. **Write `adapters/<name>.py`**, and nothing else here. The comments in it and
   [docs/ADDING_A_SERVER.md](docs/ADDING_A_SERVER.md) say what each method has to do.
4. **`./bench try <name>` until nothing is wrong.** It says which line of the adapter an
   error came from, and the server's own log is in `runs/try-<name>/logs`. Write a method
   or two, try, and go on. Look into each line that begins with `look`.
   It can't tell whether `setup` turned everything off, or whether `notes` says all that
   it should: go through those two yourself.
5. **`./bench run -p quick --servers <name>`**, then with the servers that they want to
   compare it with. `summary.json` in the run's folder has every figure for you to read,
   and `report.html` is for them.
6. **Say what you found**: what the report says under "In this run", what failed, and what the
   adapter can't do. One quick round shows large differences only.

- An answer that is wrong is mended in the adapter, or is a fault of the server to tell
  them about. Never in the checks or the tests, and never by having `count`, `unread` or
  `busy` say what isn't so: the figures would be of nothing.
- Turn off for it what is off for the others, and tune nothing else. If a faster setting is
  its default, leave it; if it isn't, leave that too.
- To make the server itself faster, measure the one test that is about it before and after,
  such as `--tests library.scan --rounds 3`, with both builds in one run
  ([how](docs/ADDING_A_SERVER.md)). A change smaller than how much the rounds differ is none.
- Their server may not be public. Don't share its figures, its image or its adapter.

## What keeps it fair

- **No server is the favorite.** Nothing in the code, the docs or the reports says which
  server is the best or the fastest, and no example, color or order singles one out.
  Servers are listed by their names. A table shades the best result of each row, by the
  same rule for every server and in a color that is no server's. A result with a † is
  never shaded, as it can't be compared, and a shaded one with a * has that in plain
  sight, with its note below.
- **The same work for all.** If a test asks one server for something that another isn't
  asked for, fix the test or say so in that server's `notes`. A figure for less work is
  marked, not shown as if it were better.
- **Defaults stay.** Don't tune a server, and don't change a setting for one that the
  others don't get, except where a test can't be done without it. Then it goes in `notes`.
- **Look for why, before you believe a figure.** One that surprises you is a mistake in
  the test until you know what the server did. Read its log in `runs/<date>/logs`, look at
  its processes, and check it against the server's source where there is one.
- **No score and no ranking.** One number for a server would be our opinion of what
  matters. The reports show each figure, and the reader weighs them.
- **Every caveat that you find goes in `method.py`**, next to the test that it is about.

## Measuring

- Don't touch the containers while a run is going: no sign-in, no request, no
  `docker exec`. A second sign-in has ended a whole load test before.
- Don't run anything else that is heavy beside it, such as a build or a second run. The
  report names what was measured while the computer was slowed down: run that again before
  you say anything about a server.
- `./bench run -p quick` takes about half an hour and is for finding mistakes. Three rounds
  or more are for comparing.
- Wait for a server to rest before you time the next thing (`job.rest()`). What one test
  leaves behind would otherwise be measured as part of the next.
- A test has to give the same figure alone as with all others (`./bench list` has them):
  don't rely on what another test did before it.
- Speed, cost, bitrate and picture quality have to be of the same stream: some servers
  change their encoder's settings while a film plays.
- Don't trust a count that a server may keep in a cache, or a page that it was asked for
  a moment ago.
- Only ever remove what has the label `media-server-benchmark`.

## Changing things

| You changed | Do |
|---|---|
| Anything | `python3 -m unittest discover -s tests` |
| A server's class | `./bench try <name>`. Then `./bench run -p quick --servers <name>`, and look at "What was sent" in its report |
| A test, or a new one | `tests.py`, and `STEPS` in `tests/test_benchmark.py`. Then run it alone: `./bench run -p quick --servers <one> --tests <it>` |
| What a figure means | `METHOD` goes up, with a line in `VERSIONS` (both in `method.py`) |
| What the media is like | `MADE_AS` in `media.py` goes up, or older files are taken for it |
| `method.py` | `python3 -m msbench.method`, which writes their part of docs/METHODOLOGY.md |
| A default setting | `benchmark.example.toml` has the same, which a test checks |
| How a report looks | `./bench report runs/<date>`, and look at it in light and in dark |
| How a shared result looks | `./bench add --again`, which makes the pages of all in `results/` anew |
| The website | `./bench site`, and look at it in light, in dark and on a narrow screen |

Two results can only be compared if their `METHOD` is the same, so a change to what a
figure means never goes in without it.

- Python 3.11, and nothing but its standard library. The load generator's image has what
  else is needed.
- One file for one thing, short functions, and comments that say why.
- Names, comments and docs are in plain American English. No emojis, no marketing.

## Sharing results

`./bench add runs/<date> --note "…"` copies a run to `results/` with its report as
Markdown and its charts, and writes the list in `results/README.md`. It leaves the logs
out, and refuses what looks like somebody's folder, mail or home network.

- Only add a result when its owner asks for it, and show them the folder before it is
  committed. What is in it is public from then on.
- The website makes each report anew from its measurements, as a page that somebody sends
  could hold anything. What a result says is shown as text, never as HTML.
- Don't edit a result by hand, and don't leave one out because of how a server did in it.
- A run with failures or of one round can be shared. Its report says so.

## Commits

One change each, with its tests and docs. The subject says what is different for someone
who uses this. Never commit `runs/`, `benchmark.toml`, logs, or anything with a token, a
name or an address of somebody's.
