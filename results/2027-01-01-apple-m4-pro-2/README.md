# Apple M4 Pro, 2027-01-01

Emby, Jellyfin, Plex, Pley, Silo: one at a time, each with 4 cores and 4 GB of memory, in 3 rounds. Method 1.

> Three full rounds on a Mac. Other programs were busy during a few of the tests, and the report says which.

## Overview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/glance-dark.svg">
  <img src="charts/glance-light.svg" alt="Overview" width="100%">
</picture>

## Titles listed during the scan

How many videos each server listed, in the first round.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/titles-dark.svg">
  <img src="charts/titles-light.svg" alt="Titles listed during the scan" width="100%">
</picture>

## The wait for the first picture

After pressing Play.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/playback-dark.svg">
  <img src="charts/playback-light.svg" alt="The wait for the first picture" width="100%">
</picture>

## Transcoding speed

On the processor, without a graphics chip. At 1×, a movie is converted exactly as fast as it plays.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/transcoding-dark.svg">
  <img src="charts/transcoding-light.svg" alt="Transcoding speed" width="100%">
</picture>

## What each server uses

Memory, processor and disk. The tables below have the rest.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/resources-dark.svg">
  <img src="charts/resources-light.svg" alt="What each server uses" width="100%">
</picture>

## All numbers

The median, with the lowest and highest result under it. Don't compare a figure that has a †. One that has a \* has a note under its table.

### Startup

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| First start | 1.01 s<br><sub>0.67 to 1.10 s</sub> | 4.97 s<br><sub>4.80 to 5.05 s</sub> | 0.89 s<br><sub>0.89 to 0.96 s</sub> | 0.23 s<br><sub>0.23 to 0.24 s</sub> | 5.39 s<br><sub>5.24 to 6.16 s</sub> |
| Restart, no library yet | 0.62 s<br><sub>0.61 to 0.63 s</sub> | 2.78 s<br><sub>2.77 to 2.97 s</sub> | 0.13 s<br><sub>0.12 to 0.15 s</sub> | 0.08 s<br><sub>0.07 to 0.08 s</sub> | 0.83 s<br><sub>0.79 to 0.85 s</sub> |
| Restart with a library | 0.63 s<br><sub>0.62 to 0.65 s</sub> | 2.71 s<br><sub>2.70 to 2.73 s</sub> | 0.15 s<br><sub>0.15 to 0.16 s</sub> | 0.08 s<br><sub>0.08 to 0.09 s</sub> | 0.91 s<br><sub>0.88 to 1.20 s</sub> |
| Restart until a movie plays | 1.09 s<br><sub>1.09 to 1.12 s</sub> | 3.40 s<br><sub>3.38 to 3.40 s</sub> | 0.44 s<br><sub>0.44 to 0.45 s</sub> | 0.17 s<br><sub>0.17 to 0.19 s</sub> | 1.05 s<br><sub>1.04 to 1.46 s</sub> |

<details>
<summary>How this is measured</summary>

The clock starts when Docker says that the container has started. It stops at the first answer from a server that's ready. The server is asked every 5 ms, and an answer that it's still loading doesn't count. For “Restart until a movie plays”, the client then signs in, finds a movie and asks for it until it plays.

- Each start is timed once per round, so a single slow read from the disk can show.
- On its first start, a server creates its database and keys. That only happens once.
- Some servers answer before they're fully ready, and others only after. “Restart until a movie plays” treats them all the same.
- An update that changes the database, or a much larger library, can make a restart take longer than here.
</details>

### Library

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| First title listed | 0.26 s<br><sub>0.26 to 0.27 s</sub> | 0.57 s<br><sub>0.56 to 0.57 s</sub> | 0.26 s<br><sub>0.26 to 0.27 s</sub> | 0.27 s<br><sub>0.26 to 0.27 s</sub> | 2.29 s<br><sub>2.28 to 2.32 s</sub> |
| All titles listed | 5.59 s<br><sub>5.37 to 5.60 s</sub> | 1.11 s<br><sub>1.10 to 1.35 s</sub> | 7 min 20 s<br><sub>7 min 20 s to 7 min 20 s</sub> | 2.37 s<br><sub>2.34 to 2.37 s</sub> | 14.1 s<br><sub>14.0 to 14.4 s</sub> |
| Scan finished | 12.0 s<br><sub>11.6 to 12.1 s</sub> | 50.0 s \*<br><sub>49.8 to 51.8 s</sub> | 7 min 30 s \*<br><sub>7 min 30 s to 7 min 30 s</sub> | 2.37 s<br><sub>2.34 to 2.37 s</sub> | 14.1 s \*<br><sub>14.0 to 14.4 s</sub> |
| Scan and background work | 12.0 s<br><sub>11.6 to 12.1 s</sub> | 50.1 s \*<br><sub>49.9 to 51.8 s</sub> | 7 min 30 s \*<br><sub>7 min 30 s to 7 min 31 s</sub> | 2.37 s<br><sub>2.34 to 2.37 s</sub> | 53.9 s \*<br><sub>52.9 to 54.0 s</sub> |
| Processor time for a scan | 16 s<br><sub>16 to 16 s</sub> | 69 s \*<br><sub>69 to 71 s</sub> | 645 s \*<br><sub>644 to 647 s</sub> | 4.50 s<br><sub>4.44 to 4.59 s</sub> | 118 s \*<br><sub>116 to 118 s</sub> |
| Rescan, nothing changed | 0.34 s<br><sub>0.33 to 0.35 s</sub> | 1.17 s<br><sub>1.15 to 1.17 s</sub> | 1.15 s<br><sub>1.09 to 1.61 s</sub> | 0.07 s<br><sub>0.05 to 1.09 s</sub> | 1.42 s<br><sub>0.77 to 1.71 s</sub> |
| Processor time for a rescan | 0.33 s<br><sub>0.32 to 0.34 s</sub> | 1.48 s<br><sub>1.43 to 1.49 s</sub> | 0.23 s<br><sub>0.23 to 0.23 s</sub> | 0.09 s<br><sub>0.09 to 0.09 s</sub> | 0.48 s<br><sub>0.46 to 0.52 s</sub> |
| New movies added | 0.32 s<br><sub>0.32 to 0.32 s</sub> | 0.73 s<br><sub>0.73 to 0.75 s</sub> | 6.74 s<br><sub>6.72 to 6.75 s</sub> | 1.10 s<br><sub>1.08 to 1.11 s</sub> | 0.44 s<br><sub>0.43 to 0.45 s</sub> |

\* Jellyfin: reads as many files at once as there are cores, minus 3, so one at a time with 4 cores. It also makes a blurred preview of each poster.<br>
\* Plex: takes pictures out of every video during the scan, which is most of its time. No setting was found that turns that off.<br>
\* Silo: makes its posters in every size during the scan and after it, which others do when one is first requested.

<details>
<summary>How this is measured</summary>

The clock starts with the scan: when the first library is added, or for a server that has to be told to scan, when it's told. The scan is finished when the server lists every video, says that it's done, and knows the codec of the first 100 movies and the first 100 episodes. If a server's list has no codec for episodes, it has to know their length.

Background work is finished once the server uses less than 12% of a core for 4 seconds. It's watched for 5 minutes, and the report names any server that needs longer.

A rescan can be over before anyone could ask about it. It ends when the server last used a third of a core for 20 ms, or when the server says that it's done, whichever is later.

- The test videos are 20 seconds long and on a fast disk. A scan reads only a little of each file, so their length hardly matters. On a slow disk or a network share, reading takes most of the time, and the servers end up closer together.
- Most files are H.264 or HEVC in MKV and MP4, as in most libraries, with a few in AV1, TS and AVI. A server can be much faster with one type than with another, so an unusual library gives other results.
- Online metadata is off. In most homes, downloading it takes longer than the scan.
- Servers don't all do the same work in a scan, and some of it can't be turned off. Plex takes pictures out of every video, Silo makes its posters in every size, and Jellyfin makes blurred previews of them. The notes on each server say more, and the poster results show the other side of it.
- How many files a server reads at once can depend on its number of cores, so results can differ with more of them.
- Most servers list a title before they've read its file. That all titles are listed doesn't mean that the scan is finished.
- The longer a scan takes, the less often a server is asked how far it is, so long scans are accurate to about 3%. Asking uses up to about 3% of a core, which is included in the scan's processor time.
- On macOS and Windows, Docker runs in a virtual machine, and the computer itself can keep that machine's disk in memory.
- New movies are found by a scan that's asked for. How soon a server notices them by itself isn't measured.
</details>

### Browsing

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Home page | 3.8 ms<br><sub>3.5 to 3.9 ms</sub> | 43 ms<br><sub>40 to 45 ms</sub> | 3.8 ms<br><sub>3.7 to 3.8 ms</sub> | 3.0 ms \*<br><sub>2.7 to 3.2 ms</sub> | 2.6 ms<br><sub>2.6 to 2.8 ms</sub> |
| First 100 movies | 2.8 ms<br><sub>2.8 to 2.9 ms</sub> | 11 ms<br><sub>9.8 to 11 ms</sub> | 6.1 ms<br><sub>6.0 to 6.1 ms</sub> | 1.3 ms \*<br><sub>1.3 to 1.4 ms</sub> | 2.9 ms<br><sub>2.8 to 2.9 ms</sub> |
| 100 movies, far down | 3.6 ms<br><sub>3.5 to 3.7 ms</sub> | 12 ms<br><sub>11 to 12 ms</sub> | 5.3 ms<br><sub>5.3 to 5.3 ms</sub> | 1.5 ms \*<br><sub>1.5 to 1.5 ms</sub> | 4.1 ms<br><sub>4.0 to 4.2 ms</sub> |
| Movie page | 0.5 ms<br><sub>0.5 to 0.5 ms</sub> | 6.6 ms<br><sub>6.3 to 6.6 ms</sub> | 0.8 ms<br><sub>0.8 to 0.8 ms</sub> | 1.0 ms \*<br><sub>1.0 to 1.1 ms</sub> | 1.3 ms<br><sub>1.3 to 1.3 ms</sub> |
| Season page | 0.3 ms<br><sub>0.3 to 0.3 ms</sub> | 6.2 ms<br><sub>6.2 to 6.3 ms</sub> | 1.6 ms<br><sub>1.6 to 1.7 ms</sub> | 0.5 ms \*<br><sub>0.5 to 0.5 ms</sub> | 3.3 ms<br><sub>3.2 to 3.3 ms</sub> |
| Search | 8.7 ms<br><sub>8.5 to 8.7 ms</sub> | 12 ms<br><sub>10 to 12 ms</sub> | 7.7 ms<br><sub>7.5 to 7.7 ms</sub> | 0.9 ms \*<br><sub>0.8 to 0.9 ms</sub> | 4.2 ms<br><sub>4.1 to 4.2 ms</sub> |
| Posters, first time | 438 ms<br><sub>429 to 443 ms</sub> | 528 ms<br><sub>528 to 544 ms</sub> | 328 ms<br><sub>327 to 333 ms</sub> | 191 ms \*<br><sub>189 to 200 ms</sub> | 7.4 ms \*<br><sub>7.1 to 9.7 ms</sub> |
| Posters, second time | 7.9 ms<br><sub>7.4 to 12 ms</sub> | 92 ms<br><sub>89 to 99 ms</sub> | 9.0 ms<br><sub>8.1 to 9.3 ms</sub> | 8.5 ms \*<br><sub>7.5 to 12 ms</sub> | 7.0 ms<br><sub>6.6 to 7.0 ms</sub> |
| First 100 movies, while transcoding | 9.8 ms<br><sub>8.3 to 10 ms</sub> | 37 ms<br><sub>33 to 46 ms</sub> | 16 ms<br><sub>13 to 16 ms</sub> | 10 ms<br><sub>8.5 to 12 ms</sub> | 9.3 ms<br><sub>9.0 to 14 ms</sub> |
| Movie page, while transcoding | 2.3 ms<br><sub>2.2 to 2.6 ms</sub> | 28 ms<br><sub>24 to 32 ms</sub> | 2.2 ms<br><sub>2.0 to 2.5 ms</sub> | 12 ms<br><sub>11 to 13 ms</sub> | 8.8 ms<br><sub>6.4 to 9.5 ms</sub> |
| Movie lists per second | 1,024/s<br><sub>999 to 1,037/s</sub> | 272/s<br><sub>265 to 273/s</sub> | 133/s<br><sub>133 to 138/s</sub> | 2,046/s<br><sub>2,016 to 2,051/s</sub> | 827/s<br><sub>826 to 830/s</sub> |
| Movie pages per second | 8,293/s<br><sub>8,200 to 8,389/s</sub> | 439/s<br><sub>436 to 446/s</sub> | 957/s<br><sub>955 to 969/s</sub> | 2,297/s<br><sub>2,239 to 2,297/s</sub> | 2,524/s<br><sub>2,444 to 2,545/s</sub> |
| Processor time for 1,000 movie lists | 3.16 s<br><sub>3.14 to 3.28 s</sub> | 12 s<br><sub>12 to 13 s</sub> | 27 s<br><sub>26 to 27 s</sub> | 1.28 s<br><sub>1.28 to 1.28 s</sub> | 4.52 s<br><sub>4.50 to 4.53 s</sub> |
| Processor time for 1,000 movie pages | 0.45 s<br><sub>0.44 to 0.45 s</sub> | 7.58 s<br><sub>7.24 to 7.68 s</sub> | 3.91 s<br><sub>3.81 to 3.91 s</sub> | 0.95 s<br><sub>0.94 to 0.98 s</sub> | 1.46 s<br><sub>1.45 to 1.50 s</sub> |

\* Pley: other programs were using the processor in 1 of 3 rounds, which can make a result worse.<br>
\* Silo: posters are made ahead of time, during the scan and after it, instead of when they're first requested.

<details>
<summary>How this is measured</summary>

Each server's own API is asked for the same things: everything on the home page, 100 movies by title, one movie, the episodes of one season, and a search. Where it's known how the server's web app asks, the requests are the same: compressed, and for a page that takes several, the first on its own and the others over 6 connections.

Each movie, season and word is requested only once, so a remembered answer doesn't count. The home page and the first 100 movies are requested again and again, as people open them. Then pages are opened while two movies are transcoded, and after that over many connections at once.

- This is only the server's part of the wait. The app then has to draw the page, which often takes longer.
- These servers answer most pages faster than anyone can notice. The differences matter with larger libraries, slower computers and more people.
- Apps load their lists in different ways. Most ask for about 100 titles at a time. Pley's app asks for 300, and then for all the others at once. Here, every server is asked for 100.
- Some servers send more with an answer than others, or have more rows on their home page. Silo's home page loads three rows first, and the others as you scroll.
- A movie page is its details and files here. Similar titles and extras, which some apps also load, aren't included.
- The account hasn't watched anything yet. A home page with years of history is more work.
- Servers resize posters in the format and quality that they pick for Chrome, so some are twice as large as others. They're 300 pixels wide, and 320 from Pley, which is the next size it makes. A server that resized them during the scan only has to send them.
- “Many at once” is far more than a household needs. It shows how much room is left on a small computer.
</details>

### Playback

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Original file: first picture | 10 ms<br><sub>6.1 to 13 ms</sub> | 29 ms<br><sub>21 to 32 ms</sub> | 11 ms<br><sub>7.2 to 15 ms</sub> | 9.0 ms<br><sub>7.4 to 10 ms</sub> | 38 ms \*<br><sub>25 to 50 ms</sub> |
| Original file: resume | 15 ms<br><sub>8.0 to 36 ms</sub> | 37 ms<br><sub>30 to 40 ms</sub> | 14 ms<br><sub>6.6 to 18 ms</sub> | 12 ms<br><sub>8.2 to 19 ms</sub> | 28 ms \*<br><sub>23 to 47 ms</sub> |
| Sound converted: first picture | 244 ms<br><sub>235 to 258 ms</sub> | 261 ms<br><sub>160 to 267 ms</sub> | 302 ms<br><sub>286 to 409 ms</sub> | 88 ms<br><sub>71 to 93 ms</sub> | 64 ms \*<br><sub>55 to 93 ms</sub> |
| Sound converted: 10 seconds ready | 301 ms<br><sub>290 to 319 ms</sub> | 270 ms<br><sub>263 to 276 ms</sub> | 302 ms<br><sub>286 to 409 ms</sub> | 204 ms<br><sub>187 to 211 ms</sub> | 97 ms \*<br><sub>88 to 143 ms</sub> |
| Sound converted: skip ahead | 259 ms<br><sub>199 to 310 ms</sub> | 416 ms<br><sub>412 to 511 ms</sub> | 509 ms<br><sub>326 to 515 ms</sub> | 77 ms<br><sub>47 to 115 ms</sub> | 53 ms \*<br><sub>41 to 86 ms</sub> |
| Sound converted: resume | 253 ms<br><sub>184 to 345 ms</sub> | 692 ms<br><sub>678 to 786 ms</sub> | 299 ms<br><sub>294 to 304 ms</sub> | 96 ms<br><sub>79 to 161 ms</sub> | 76 ms \*<br><sub>66 to 101 ms</sub> |
| 1080p to 720p: first picture | 378 ms<br><sub>369 to 434 ms</sub> | 672 ms<br><sub>660 to 678 ms</sub> | 473 ms<br><sub>459 to 478 ms</sub> | 289 ms<br><sub>275 to 299 ms</sub> | 714 ms \*<br><sub>687 to 912 ms</sub> |
| 1080p to 720p: 10 seconds ready | 1.09 s<br><sub>1.03 to 1.10 s</sub> | 1.31 s<br><sub>1.30 to 1.32 s</sub> | 1.18 s<br><sub>1.17 to 1.29 s</sub> | 0.88 s<br><sub>0.86 to 0.92 s</sub> | 1.40 s \*<br><sub>1.36 to 1.71 s</sub> |
| 1080p to 720p: skip ahead | 0.51 s<br><sub>0.45 to 0.59 s</sub> | 1.05 s<br><sub>0.94 to 1.14 s</sub> | 0.51 s<br><sub>0.50 to 0.52 s</sub> | 0.35 s<br><sub>0.31 to 0.48 s</sub> | 0.56 s \*<br><sub>0.43 to 0.71 s</sub> |
| 1080p to 720p: resume | 0.48 s<br><sub>0.42 to 0.60 s</sub> | 1.86 s<br><sub>1.74 to 1.96 s</sub> | 0.57 s<br><sub>0.47 to 0.67 s</sub> | 0.37 s<br><sub>0.34 to 0.43 s</sub> | 0.88 s \*<br><sub>0.72 to 1.00 s</sub> |
| 4K HDR to 1080p: first picture | 1.60 s †<br><sub>1.55 to 1.65 s</sub> | 1.78 s<br><sub>1.77 to 1.88 s</sub> | 0.53 s †<br><sub>0.43 to 0.54 s</sub> | 0.65 s<br><sub>0.63 to 0.68 s</sub> | 1.16 s<br><sub>1.13 to 1.18 s</sub> |
| 4K HDR to 1080p: 10 seconds ready | 5.59 s †<br><sub>5.55 to 5.69 s</sub> | 4.14 s<br><sub>4.11 to 4.24 s</sub> | 2.66 s †<br><sub>2.55 to 2.67 s</sub> | 2.53 s<br><sub>2.49 to 2.56 s</sub> | 2.73 s<br><sub>2.69 to 2.77 s</sub> |
| 4K HDR to 1080p: skip ahead | 2.23 s †<br><sub>2.10 to 2.99 s</sub> | 2.72 s<br><sub>2.52 to 3.07 s</sub> | 0.81 s †<br><sub>0.60 to 0.92 s</sub> | 0.85 s<br><sub>0.80 to 0.91 s</sub> | 1.02 s<br><sub>0.95 to 1.04 s</sub> |
| 4K HDR to 1080p: resume | 1.92 s †<br><sub>1.69 to 2.31 s</sub> | 4.18 s<br><sub>4.06 to 4.40 s</sub> | 0.74 s †<br><sub>0.63 to 0.84 s</sub> | 0.78 s<br><sub>0.74 to 0.96 s</sub> | 1.24 s<br><sub>1.21 to 1.52 s</sub> |

† Emby: HDR conversion isn't available without Emby Premiere, so don't compare this result.<br>
† Plex: HDR conversion isn't available without Plex Pass, so don't compare this result.<br>
\* Silo: other programs were using the processor in 1 of 3 rounds, which can make a result worse.

<details>
<summary>How this is measured</summary>

The clock starts with the request to play. It stops when the client has enough for the first picture: the first 2 MB of a file, or the playlists and the first segment of a stream. It's also timed until 10 seconds are ready, after skipping far ahead, and when a movie is resumed in the middle.

- The player's own work isn't included. Decoding and drawing can take longer than these waits.
- Servers cut streams into segments of different lengths, and a short first one arrives sooner. “10 seconds ready” evens that out. Only whole segments are loaded, so with long ones it can be a few seconds more.
- The client plays only what a web browser does. Many TV apps play HEVC, HDR, MKV and AC-3 as they are, and need none of these conversions.
- After skipping, it's checked that the server sends the segment it lists for that place, but not that the place is right to the second.
- Every server is asked for HLS, so that one client can play from all of them. Some servers' own apps would use DASH or a single file.
- The network has no delay here. Away from home, each request that a server needs before the first picture takes a round trip longer.
- The test movies are in memory already, so a disk that has to wake up isn't part of this.
- The very first playback of each kind isn't counted. It's in results.jsonl.
- Some servers only convert HDR colors with a paid plan, which the tests don't have.
</details>

### Streaming

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Original file: total speed | 10.99 GB/s<br><sub>10.79 to 11.84 GB/s</sub> | 3.93 GB/s<br><sub>3.78 to 4.12 GB/s</sub> | 5.51 GB/s<br><sub>5.44 to 6.09 GB/s</sub> | 12.54 GB/s<br><sub>12.45 to 12.65 GB/s</sub> | 12.12 GB/s<br><sub>11.55 to 12.33 GB/s</sub> |
| Original file: processor time per GB | 0.28 s<br><sub>0.26 to 0.31 s</sub> | 0.85 s<br><sub>0.85 to 0.89 s</sub> | 3.23 s<br><sub>3.16 to 3.42 s</sub> | 0.24 s<br><sub>0.24 to 0.24 s</sub> | 0.21 s<br><sub>0.20 to 0.22 s</sub> |
| Sound converted: speed, 1 stream | 60.7×<br><sub>58.8 to 66.7×</sub> | 146×<br><sub>138 to 162×</sub> | 73.9×<br><sub>65.9 to 74.6×</sub> | 72.1×<br><sub>69.0 to 72.6×</sub> | 200×<br><sub>162 to 201×</sub> |
| Sound converted: speed, 4 streams | 63.4×<br><sub>62.9 to 64.7×</sub> | 103×<br><sub>85.8 to 106×</sub> | 55.7×<br><sub>54.4 to 57.1×</sub> | 58.9×<br><sub>58.5 to 59.0×</sub> | 106×<br><sub>91.4 to 111×</sub> |
| Sound converted: processor time, 1 stream | 1.03 s<br><sub>0.93 to 1.06 s</sub> | 0.64 s<br><sub>0.59 to 0.69 s</sub> | 1.02 s<br><sub>1.02 to 1.15 s</sub> | 1.03 s<br><sub>1.02 to 1.09 s</sub> | 0.47 s<br><sub>0.46 to 0.53 s</sub> |
| Sound converted: processor time, 4 streams | 0.93 s<br><sub>0.92 to 0.95 s</sub> | 0.56 s<br><sub>0.55 to 0.65 s</sub> | 1.01 s<br><sub>1.00 to 1.02 s</sub> | 0.99 s<br><sub>0.99 to 1.00 s</sub> | 0.48 s<br><sub>0.46 to 0.52 s</sub> |

<details>
<summary>How this is measured</summary>

Eight viewers download the original file in pieces of 8 MB, as fast as they can. Then the video is sent as it is with only its sound converted, and is loaded as fast as the server makes it. Speed and processor time count from the first segment to the last one that arrives within a few seconds. With several streams, the speed is that of the slowest.

- Every server sends files faster than a home network can carry them, so the processor time matters more than the speed.
- With only the sound converted, every stream is far faster than anyone needs. Here too, the processor time says more.
- At home, some servers slow a stream down once it's a few minutes ahead of the viewer. That's off here.
</details>

### Transcoding

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| 1080p to 720p: speed, 1 stream | 13.2×<br><sub>13.1 to 13.2×</sub> | 12.6×<br><sub>12.5 to 12.7×</sub> | 12.5×<br><sub>12.3 to 12.5×</sub> | 7.7×<br><sub>7.7 to 8.1×</sub> | 7.3×<br><sub>7.1 to 7.3×</sub> |
| 1080p to 720p: speed, 2 streams | 7.4×<br><sub>7.3 to 7.4×</sub> | 6.6×<br><sub>6.5 to 6.7×</sub> | 7.4× \*<br><sub>7.2 to 7.4×</sub> | 3.9× \*<br><sub>3.8 to 3.9×</sub> | 3.9×<br><sub>3.9 to 3.9×</sub> |
| 1080p to 720p: speed, 4 streams | 3.7×<br><sub>3.7 to 3.8×</sub> | 3.4×<br><sub>3.4 to 3.5×</sub> | 3.6× \*<br><sub>3.4 to 3.7×</sub> | 2.7× \*<br><sub>2.7 to 2.8×</sub> | 2.1×<br><sub>2.1 to 2.1×</sub> |
| 1080p to 720p: processor time, 1 stream | 16 s<br><sub>16 to 16 s</sub> | 18 s<br><sub>18 to 18 s</sub> | 16 s<br><sub>16 to 16 s</sub> | 30 s<br><sub>28 to 30 s</sub> | 32 s<br><sub>32 to 33 s</sub> |
| 1080p to 720p: processor time, 2 streams | 16 s<br><sub>16 to 16 s</sub> | 18 s<br><sub>18 to 18 s</sub> | 16 s \*<br><sub>16 to 16 s</sub> | 31 s \*<br><sub>31 to 31 s</sub> | 31 s<br><sub>31 to 32 s</sub> |
| 1080p to 720p: processor time, 4 streams | 16 s<br><sub>16 to 16 s</sub> | 18 s<br><sub>17 to 18 s</sub> | 16 s \*<br><sub>16 to 17 s</sub> | 22 s \*<br><sub>22 to 22 s</sub> | 31 s<br><sub>31 to 31 s</sub> |
| 4K HDR to 1080p: speed, 1 stream | 2.3× †<br><sub>2.3 to 2.3×</sub> | 3.8×<br><sub>3.8 to 3.9×</sub> | 4.3× †<br><sub>4.2 to 4.3×</sub> | 3.9× \*<br><sub>3.8 to 4.0×</sub> | 4.1×<br><sub>4.1 to 4.1×</sub> |
| 4K HDR to 1080p: speed, 2 streams | 1.3× †<br><sub>1.3 to 1.3×</sub> | 2.1×<br><sub>2.1 to 2.1×</sub> | 2.4× † \*<br><sub>2.0 to 2.4×</sub> | 2.3× \*<br><sub>2.3 to 2.4×</sub> | 2.2×<br><sub>2.2 to 2.3×</sub> |
| 4K HDR to 1080p: speed, 4 streams | 0.6× †<br><sub>0.6 to 0.6×</sub> | 1.1×<br><sub>1.1 to 1.1×</sub> | 1.2× † \*<br><sub>1.0 to 1.2×</sub> | 1.2× \*<br><sub>1.2 to 1.2×</sub> | 1.2×<br><sub>1.2 to 1.2×</sub> |
| 4K HDR to 1080p: processor time, 1 stream | 93 s †<br><sub>93 to 94 s</sub> | 55 s<br><sub>55 to 56 s</sub> | 49 s †<br><sub>49 to 51 s</sub> | 55 s \*<br><sub>54 to 55 s</sub> | 53 s<br><sub>53 to 53 s</sub> |
| 4K HDR to 1080p: processor time, 2 streams | 98 s †<br><sub>97 to 99 s</sub> | 58 s<br><sub>57 to 58 s</sub> | 50 s † \*<br><sub>50 to 61 s</sub> | 50 s \*<br><sub>50 to 51 s</sub> | 54 s<br><sub>54 to 55 s</sub> |
| 4K HDR to 1080p: processor time, 4 streams | 107 s †<br><sub>100 to 112 s</sub> | 62 s<br><sub>58 to 62 s</sub> | 52 s † \*<br><sub>51 to 57 s</sub> | 50 s \*<br><sub>50 to 53 s</sub> | 57 s<br><sub>57 to 58 s</sub> |
| Picture quality at 720p | 89.0<br><sub>at 1.8 Mbit/s</sub><br><sub>89.0 to 89.0</sub> | 89.8<br><sub>at 1.7 Mbit/s</sub><br><sub>89.8 to 89.8</sub> | 88.8<br><sub>at 1.8 Mbit/s</sub><br><sub>88.8 to 88.8</sub> | 94.7<br><sub>at 2.8 Mbit/s</sub><br><sub>94.4 to 94.8</sub> | 95.0<br><sub>at 2.0 Mbit/s</sub><br><sub>95.0 to 95.0</sub> |
| Picture quality, weakest moments | 83.1<br><sub>83.1 to 83.1</sub> | 83.6<br><sub>83.6 to 83.6</sub> | 83.5<br><sub>83.5 to 83.5</sub> | 90.6<br><sub>90.1 to 90.6</sub> | 91.1<br><sub>91.1 to 91.1</sub> |

† Emby: HDR conversion isn't available without Emby Premiere, so don't compare this result.<br>
† Plex: HDR conversion isn't available without Plex Pass, so don't compare this result.<br>
\* Plex: other programs were using the processor in 1 of 3 rounds, which can make a result worse.<br>
\* Pley: lowers its picture quality to keep up when the processor is busy. Quality was only measured with one 1080p stream.

<details>
<summary>How this is measured</summary>

Streams are loaded as fast as the server makes them. Speed is how many seconds of video are ready for each second that passes: 1× just keeps up with playback, and below that the movie stops. It counts from the first segment to the last one that arrives within a few seconds. With several streams, it's that of the slowest.

Picture quality compares the first minute of a single stream with the original. It uses VMAF, which is made to match what viewers see.

- The processor does all of the work. With a graphics chip the results can be different, and some servers only use one with a paid plan.
- Each server picks its own encoder settings, and some change them while a movie plays. Faster settings can give a worse picture or a higher bitrate, so look at speed, quality and bitrate together.
- Quality is only measured with one stream. A server that picks faster settings when it's busy can have a worse picture with several.
- Quality is measured with one movie at 720p, and not for 4K HDR. Generated movies are simpler than real ones, so results with the two can't be compared.
- A striped bar means that the server didn't send what was asked for, so its work can't be compared.
- No subtitles are drawn into the picture, which is what many real transcodes are for.
</details>

### Resources

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Memory at rest | 269 MB<br><sub>266 to 275 MB</sub> | 354 MB<br><sub>347 to 358 MB</sub> | 53 MB<br><sub>52 to 58 MB</sub> | 191 MB<br><sub>165 to 191 MB</sub> | 206 MB<br><sub>206 to 212 MB</sub> |
| Peak memory: library scan | 263 MB<br><sub>261 to 272 MB</sub> | 601 MB<br><sub>569 to 608 MB</sub> | 584 MB<br><sub>559 to 660 MB</sub> | 162 MB<br><sub>126 to 190 MB</sub> | 706 MB<br><sub>689 to 717 MB</sub> |
| Peak memory: many movie lists | 266 MB<br><sub>264 to 272 MB</sub> | 362 MB<br><sub>361 to 397 MB</sub> | 80 MB<br><sub>80 to 84 MB</sub> | 339 MB<br><sub>332 to 350 MB</sub> | 643 MB<br><sub>620 to 673 MB</sub> |
| Peak memory: many movie pages | 262 MB<br><sub>254 to 268 MB</sub> | 363 MB<br><sub>356 to 367 MB</sub> | 66 MB<br><sub>66 to 67 MB</sub> | 216 MB<br><sub>201 to 225 MB</sub> | 605 MB<br><sub>605 to 658 MB</sub> |
| Peak memory: original file | 200 MB<br><sub>200 to 203 MB</sub> | 255 MB<br><sub>252 to 260 MB</sub> | 250 MB<br><sub>247 to 273 MB</sub> | 189 MB<br><sub>185 to 193 MB</sub> | 337 MB<br><sub>331 to 338 MB</sub> |
| Peak memory: sound converted, 1 stream | 211 MB<br><sub>208 to 211 MB</sub> | 298 MB<br><sub>297 to 303 MB</sub> | 88 MB<br><sub>88 to 95 MB</sub> | 223 MB<br><sub>222 to 231 MB</sub> | 372 MB<br><sub>362 to 373 MB</sub> |
| Peak memory: sound converted, 4 streams | 231 MB<br><sub>231 to 235 MB</sub> | 451 MB<br><sub>451 to 453 MB</sub> | 109 MB<br><sub>108 to 115 MB</sub> | 132 MB<br><sub>122 to 146 MB</sub> | 461 MB<br><sub>457 to 461 MB</sub> |
| Peak memory: 1080p to 720p, 1 stream | 373 MB<br><sub>373 to 377 MB</sub> | 482 MB<br><sub>481 to 485 MB</sub> | 254 MB<br><sub>253 to 260 MB</sub> | 336 MB<br><sub>327 to 339 MB</sub> | 597 MB<br><sub>594 to 603 MB</sub> |
| Peak memory: 1080p to 720p, 2 streams | 552 MB<br><sub>551 to 556 MB</sub> | 692 MB<br><sub>689 to 696 MB</sub> | 425 MB<br><sub>425 to 431 MB</sub> | 590 MB<br><sub>585 to 611 MB</sub> | 772 MB<br><sub>743 to 779 MB</sub> |
| Peak memory: 1080p to 720p, 4 streams | 888 MB<br><sub>883 to 891 MB</sub> | 1.14 GB<br><sub>1.12 to 1.14 GB</sub> | 751 MB<br><sub>751 to 758 MB</sub> | 940 MB<br><sub>926 to 942 MB</sub> | 1.17 GB<br><sub>1.14 to 1.18 GB</sub> |
| Peak memory: 4K HDR to 1080p, 1 stream | 871 MB †<br><sub>867 to 875 MB</sub> | 964 MB<br><sub>962 to 966 MB</sub> | 719 MB †<br><sub>716 to 723 MB</sub> | 858 MB<br><sub>850 to 870 MB</sub> | 816 MB<br><sub>789 to 818 MB</sub> |
| Peak memory: 4K HDR to 1080p, 2 streams | 1.53 GB †<br><sub>1.52 to 1.53 GB</sub> | 1.69 GB<br><sub>1.69 to 1.69 GB</sub> | 1.38 GB †<br><sub>1.37 to 1.38 GB</sub> | 1.37 GB<br><sub>1.36 to 1.38 GB</sub> | 1.29 GB<br><sub>1.27 to 1.31 GB</sub> |
| Peak memory: 4K HDR to 1080p, 4 streams | 2.85 GB †<br><sub>2.84 to 2.85 GB</sub> | 3.13 GB<br><sub>3.13 to 3.14 GB</sub> | 2.69 GB †<br><sub>2.69 to 2.70 GB</sub> | 2.62 GB<br><sub>2.61 to 2.64 GB</sub> | 2.28 GB<br><sub>2.26 to 2.30 GB</sub> |
| Processor at rest | 0.1%<br><sub>0.1 to 0.1%</sub> | 0.2%<br><sub>0.2 to 0.3%</sub> | 0.5%<br><sub>0.5 to 0.6%</sub> | 0.2%<br><sub>0.1 to 0.2%</sub> | 1.7%<br><sub>1.5 to 2.3%</sub> |
| Cores used: library scan | 1.36<br><sub>1.33 to 1.36</sub> | 1.38<br><sub>1.37 to 1.38</sub> | 1.43<br><sub>1.43 to 1.44</sub> | 1.92<br><sub>1.87 to 1.94</sub> | 2.20<br><sub>2.19 to 2.20</sub> |
| Cores used: many movie lists | 3.25<br><sub>3.24 to 3.27</sub> | 3.32<br><sub>3.16 to 3.46</sub> | 3.56<br><sub>3.54 to 3.60</sub> | 2.61<br><sub>2.58 to 2.62</sub> | 3.73<br><sub>3.73 to 3.74</sub> |
| Cores used: many movie pages | 3.70<br><sub>3.68 to 3.73</sub> | 3.35<br><sub>3.17 to 3.38</sub> | 3.73<br><sub>3.69 to 3.74</sub> | 2.18<br><sub>2.16 to 2.18</sub> | 3.67<br><sub>3.67 to 3.70</sub> |
| Cores used: original file | 3.36<br><sub>2.80 to 3.43</sub> | 3.36<br><sub>3.36 to 3.51</sub> | 3.05<br><sub>3.02 to 3.09</sub> | 3.01<br><sub>2.99 to 3.01</sub> | 2.56<br><sub>2.51 to 2.59</sub> |
| Cores used: sound converted, 1 stream | 1.04<br><sub>1.04 to 1.04</sub> | 1.58<br><sub>1.57 to 1.59</sub> | 1.26<br><sub>1.25 to 1.26</sub> | 1.24<br><sub>1.24 to 1.25</sub> | 1.54<br><sub>1.44 to 1.57</sub> |
| Cores used: sound converted, 4 streams | 4.00<br><sub>3.97 to 4.00</sub> | 3.98<br><sub>3.73 to 3.99</sub> | 3.95<br><sub>3.95 to 3.97</sub> | 4.00<br><sub>4.00 to 4.00</sub> | 3.41<br><sub>3.19 to 3.42</sub> |
| Cores used: 1080p to 720p, 1 stream | 3.49<br><sub>3.48 to 3.51</sub> | 3.79<br><sub>3.78 to 3.80</sub> | 3.29<br><sub>3.26 to 3.30</sub> | 3.86<br><sub>3.85 to 3.86</sub> | 3.87<br><sub>3.86 to 3.87</sub> |
| Cores used: 1080p to 720p, 2 streams | 3.94<br><sub>3.94 to 3.94</sub> | 3.97<br><sub>3.97 to 3.98</sub> | 3.93 \*<br><sub>3.92 to 3.94</sub> | 3.97<br><sub>3.97 to 3.99</sub> | 3.98<br><sub>3.98 to 3.98</sub> |
| Cores used: 1080p to 720p, 4 streams | 3.99<br><sub>3.99 to 4.00</sub> | 4.00<br><sub>4.00 to 4.00</sub> | 3.98 \*<br><sub>3.98 to 3.99</sub> | 4.00<br><sub>4.00 to 4.00</sub> | 4.00<br><sub>4.00 to 4.00</sub> |
| Cores used: 4K HDR to 1080p, 1 stream | 3.54 †<br><sub>3.53 to 3.55</sub> | 3.55<br><sub>3.54 to 3.56</sub> | 3.53 †<br><sub>3.52 to 3.55</sub> | 3.56<br><sub>3.54 to 3.56</sub> | 3.60<br><sub>3.59 to 3.60</sub> |
| Cores used: 4K HDR to 1080p, 2 streams | 3.97 †<br><sub>3.96 to 3.97</sub> | 3.97<br><sub>3.97 to 3.97</sub> | 3.95 † \*<br><sub>3.95 to 3.96</sub> | 3.94<br><sub>3.94 to 3.95</sub> | 3.97<br><sub>3.96 to 3.97</sub> |
| Cores used: 4K HDR to 1080p, 4 streams | 4.00 †<br><sub>4.00 to 4.00</sub> | 4.00<br><sub>4.00 to 4.00</sub> | 3.99 † \*<br><sub>3.99 to 4.00</sub> | 4.00<br><sub>4.00 to 4.00</sub> | 4.00<br><sub>4.00 to 4.00</sub> |
| Data on disk | 15 MB<br><sub>15 to 15 MB</sub> | 22 MB<br><sub>22 to 22 MB</sub> | 650 MB<br><sub>649 to 650 MB</sub> | 12 MB<br><sub>12 to 12 MB</sub> | 1.64 GB<br><sub>1.64 to 1.64 GB</sub> |
| Install size | 518 MB<br><sub>518 to 518 MB</sub> | 1.30 GB<br><sub>1.30 to 1.30 GB</sub> | 532 MB<br><sub>532 to 532 MB</sub> | 796 MB<br><sub>796 to 796 MB</sub> | 2.91 GB<br><sub>2.91 to 2.91 GB</sub> |
| Read from disk by a scan | 1.32 GB<br><sub>1.32 to 1.34 GB</sub> | 1.86 GB<br><sub>1.86 to 1.92 GB</sub> | 2.43 GB<br><sub>2.42 to 2.43 GB</sub> | 1.86 GB<br><sub>1.86 to 1.86 GB</sub> | 2.53 GB<br><sub>2.53 to 2.53 GB</sub> |
| Written to disk by a scan | 639 MB<br><sub>639 to 640 MB</sub> | 1.20 GB<br><sub>1.20 to 1.20 GB</sub> | 1.61 GB<br><sub>1.60 to 1.61 GB</sub> | 11 MB<br><sub>11 to 11 MB</sub> | 1.62 GB<br><sub>1.62 to 1.63 GB</sub> |

† Emby: HDR conversion isn't available without Emby Premiere, so don't compare this result.<br>
† Plex: HDR conversion isn't available without Plex Pass, so don't compare this result.<br>
\* Plex: other programs were using the processor in 1 of 3 rounds, which can make a result worse.

<details>
<summary>How this is measured</summary>

These are the system's own counters for the container, with every process that the server starts: processor time, memory, checked four times a second, and what's read from and written to the disk. They cover scans, many requests at once, streams, and the server at rest. “At rest” is after the library tests, once the memory has stopped going down.

- Memory is what the server itself asked for. The files that the system keeps in memory for it aren't counted, as it gives them back when something else needs the room; `docker stats` includes some of them. Streams that a server keeps in shared memory are counted.
- A database or a program that a server maps into memory from a file isn't counted either.
- How much data is on disk depends on the posters. Plex and Silo keep copies of them, and real ones come in all sizes.
- A peak shorter than a quarter of a second can be missed.
- Some servers give memory back only many minutes after a scan, which is later than this test looks.
- Using more cores isn't worse by itself, as work that's done sooner uses more at once. Processor time says what a scan or a minute of video really takes.
- Nightly jobs, such as backups and cleanup, aren't included, and neither is what's written over a day at rest.
- If a server's container has its own database in it, as Silo's does, that's part of every figure.
</details>

## What each server sent

Every stream was saved and checked, as a server that sends less has less to do. Its bitrate is only listed.

| Playback | Server | Picture | Video | Sound | Bitrate |  |
|---|---|---|---|---|---|---|
| Original file | Emby | 1920 × 1080 | h264 | aac, 2 channels | same as the file | as requested |
| Original file | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | same as the file | as requested |
| Original file | Plex | 1920 × 1080 | h264 | aac, 2 channels | same as the file | as requested |
| Original file | Pley | 1920 × 1080 | h264 | aac, 2 channels | same as the file | as requested |
| Original file | Silo | 1920 × 1080 | h264 | aac, 2 channels | same as the file | as requested |
| Sound converted | Emby | 1920 × 1080 | h264 | aac, 2 channels | 8.5 Mbit/s | as requested |
| Sound converted | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | 8.3 Mbit/s | as requested |
| Sound converted | Plex | 1920 × 1080 | h264 | aac, 2 channels | 9.8 Mbit/s | as requested |
| Sound converted | Pley | 1920 × 1080 | h264 | aac, 2 channels | 8.5 Mbit/s | as requested |
| Sound converted | Silo | 1920 × 1080 | h264 | aac, 2 channels | 8.3 Mbit/s | as requested |
| 1080p to 720p | Emby | 1280 × 720 | h264 | aac, 2 channels | 1.8 Mbit/s | as requested |
| 1080p to 720p | Jellyfin | 1280 × 720 | h264 | aac, 2 channels | 1.7 Mbit/s | as requested |
| 1080p to 720p | Plex | 1280 × 720 | h264 | aac, 2 channels | 1.8 Mbit/s | as requested |
| 1080p to 720p | Pley | 1280 × 720 | h264 | aac, 2 channels | 2.8 Mbit/s | as requested |
| 1080p to 720p | Silo | 1280 × 720 | h264 | aac, 2 channels | 2.0 Mbit/s | as requested |
| 4K HDR to 1080p | Emby | 1920 × 1080 | h264 | aac, 2 channels | 1.2 Mbit/s | HDR conversion isn't available without Emby Premiere |
| 4K HDR to 1080p | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | 1.7 Mbit/s | as requested |
| 4K HDR to 1080p | Plex | 1920 × 1080 | h264 | aac, 2 channels | 2.0 Mbit/s | HDR conversion isn't available without Plex Pass |
| 4K HDR to 1080p | Pley | 1920 × 1080 | h264 | aac, 2 channels | 4.5 Mbit/s | as requested |
| 4K HDR to 1080p | Silo | 1920 × 1080 | h264 | aac, 2 channels | 3.2 Mbit/s | as requested |

## Versions

| Server | Version | Image | Digest |
|---|---|---|---|
| Emby | 4.10.3.0 | `emby/embyserver:latest` | `sha256:b5c1a00316672f54d91fbc96b8e5376d6a06590ddf728fcb7dd59976bbf8bab5` |
| Jellyfin | 12.4.0 | `jellyfin/jellyfin:latest` | `sha256:fea863d0cd9ec445985d9c75fc6ed64e38a1d2766cf0c250a33d553f4fc1b771` |
| Plex | 1.43.6.11212-fa660d0cd | `plexinc/pms-docker:latest` | `sha256:78be67b5a53da4ca21c9c78614486b9e54a39715f2c4eb558b451c7ff49e02ff` |
| Pley | 0.2.2 | `ghcr.io/pley-media-server/pley:latest` | `sha256:4880158c80f57dfa924c626f0dd9d3e1f55b27980cf3c8d399b202af145b233c` |
| Silo | 0.24.3 | `ghcr.io/silo-server/silo-server:latest` | `sha256:965b4e0486d0abc92c54b269ea08b80ab8e76482b7c05e3fb0ff0b4478774fc5` |

|  |  |
|---|---|
| **Computer** | Apple M4 Pro, aarch64, macOS |
| **Docker** | 29.8.2 on OrbStack, 12 cores, 13 GB |
| **Each server** | 4 cores and 4 GB of memory, one at a time |
| **Load generator** | on its own processor cores |
| **Tests** | all |
| **Library** | 2,000 generated videos |
| **Test movies** | Tears of Steel and Big Buck Bunny, 20 minutes |
| **Rounds** | 3 |
| **Command** | ./bench run |
| **Run** | 2027-01-01 23:03 UTC, took 2 h 44 min |
| **Benchmark** | version 0.1.0, commit 131ac12724df, method 1 |
| **Tools** | Python 3.13.18, FFmpeg 9.1, wrk 4.2.0, VMAF 3.0.0 |

## Methodology

- **Official images, default settings.** Every server runs from the Docker image that its makers publish, with its default settings. Each report lists what had to be changed, and msbench/servers has every setting.
- **One at a time, on the same hardware.** Each server runs alone, on the same processor cores and with the same amount of memory.
- **A clean install every round.** Every round starts each server from nothing. The order changes between rounds, so no server always goes first.
- **The same files.** All servers get the same library and the same test movies, and can't change them.
- **No internet.** Servers can't reach the internet. Plex is the exception, as it has to download the codecs it needs.
- **The same player.** One client plays from every server. It supports what a web browser does: H.264 up to 1080p with AAC in stereo, as MP4 or HLS. Servers that ask are told that it plays MP3 too, which no movie here has.
- **Extra work turned off.** Some servers do extra work during a scan that others don't. It's off wherever a setting allows it: online metadata, seek bar previews, chapter images, images taken from videos, loudness analysis, intro and credits detection, and watching folders for changes.
- **No slowing down.** Some servers slow a stream down once it's well ahead of the viewer. That saves power at home, but would hide how fast they can be, so it's off for all of them.
- **A separate load generator.** The program that sends the requests has processor cores of its own, if Docker has at least two to spare. It talks to each server directly over Docker's network.
- **A warm-up before the timing.** Each server first gets one video of each type and the test movies, and plays each of those for a moment, so work that only happens once isn't timed. Before each browsing and playback test, the benchmark waits until the server is idle, and for at least 30 seconds after a start.
- **Nothing cached for a scan.** The library is cleared from the system's memory before a scan, so it has to come from the disk. The movies are loaded into memory before they're played, so the disk makes no difference there.
- **The same container limits.** Every container has 1 GB of shared memory instead of Docker's usual 64 MB, and no swap.
- **Disturbances are noticed.** The speed of the processor and the disk is checked before and after each test. If the processor is more than 15% slower than usual, or the disk several times slower, the next test waits for up to a minute. On macOS and Linux, other programs' processor use is watched during the tests too. The report names everything that was measured during a disturbance.
- **The newest versions.** Images are downloaded again before each run, so each server is in its newest version, unless the settings name another.
- **Only compare the same tests.** Servers and tests can be run on their own, and anything a test needs is done first. Only compare runs of the same tests: without the library tests, for example, a server has less in its database and in memory while it plays movies.
- **Medians.** Every figure is the median of all tries in all rounds. Trust a difference if it's there in every round, and larger than the range of a server's own results, which is listed with each figure.

[The methodology](../../docs/METHODOLOGY.md) has the rest. These results were taken with method 1.

What to know about this run:

- **Emby**: HDR conversion isn't available without Emby Premiere, so its results for “4K HDR to 1080p” can't be compared.
- **Plex**: HDR conversion isn't available without Plex Pass, so its results for “4K HDR to 1080p” can't be compared.
- **The computer**: other programs were busy when the run began.
- **The computer**: its processor was at least 15% slower than usual, as when other programs run or it gets hot, so these servers may be faster than shown. Plex: 1080p to 720p with 4 streams, 4K HDR to 1080p with 2 streams, 4K HDR to 1080p with 4 streams.
- **The computer**: other programs were using more than 2 of its cores, so these servers may be faster than shown. Pley: browsing; Plex: 1080p to 720p with 2 streams, 1080p to 720p with 4 streams, 4K HDR to 1080p with 2 streams, 4K HDR to 1080p with 4 streams; Silo: playback (original file), playback (sound converted), playback (1080p to 720p).
- **The computer**: its disk was several times slower than usual for a small write, as when other programs, or the server itself, write a lot. These servers may be faster than shown. Jellyfin: playback (sound converted), sound converted with 1 stream, sound converted with 4 streams; Plex: sound converted with 1 stream, sound converted with 4 streams, 4K HDR to 1080p with 2 streams; Pley: sound converted with 4 streams.

About the servers:

- Emby needs Emby Premiere to convert HDR colors, and it's tested without. The setting for it is turned on here, but its 4K HDR streams are only made smaller and stay HDR, which is less work.
- If two transcodes start at the same instant soon after Emby does, both can fail for good. So each server plays every movie once before it plays several at a time, and the two movies that run while pages are opened start one after the other.
- Jellyfin reads as many files at once as it has cores, minus 3. With the 4 cores that servers get by default, that's one at a time. With more cores, it reads more.
- Converting HDR colors on the processor is off in Jellyfin by default. It's turned on here.
- When you skip or resume, Jellyfin can start its transcode twice: first from the beginning, as players need a stream's first segment before any other, and then from the right place.
- Jellyfin makes a small blurred preview of each poster during the scan. No setting turns that off.
- Plex is the only server here with internet access, as it has to download the codecs that it reads and transcodes with. That happens before anything is timed.
- Plex takes pictures out of every video during its scan, which is most of the scan's time. It takes three from an episode that it can't look up online, as here, and one from an episode that it can. No setting was found that turns this off. With online metadata, the scan itself may take less time than here, but the downloads come on top.
- Plex scans one movie at a time, and keeps its own copies of the posters that are stored beside the videos.
- Plex is tested without an account, and so without Plex Pass, which it needs to convert HDR colors. Its 4K HDR streams are made smaller but stay HDR, which is less work.
- After sending a file, Plex keeps working on one core, for longer the more it sent. That's included in its processor time per GB, and the next test waits until it's over.
- Plex's own app plays DASH where it can. Here every server is asked for HLS, which Plex cuts into longer segments.
- Pley's limit of 4 transcodes at once is raised to 32.
- Pley normally keeps its streams in memory, for as long as it slows them down once they're two minutes ahead. That's off here, so its streams are on the disk, like those of the other servers.
- Pley changes its encoder settings while it transcodes. It starts with fast ones, goes on with slower and better ones once it's ahead of the viewer, and goes back to faster ones when the processor is busy. Speed, quality and bitrate are all measured from the start of a stream.
- When you open a movie page, Pley reads the start of the file and finds its keyframes, in case you play it. That's included in the time of the page. The playback tests don't open the page first.
- Pley looks up shows online, which can't be turned off. Without the internet, as here, that fails right away.
- Silo's limit on requests is turned off, as it would refuse most of a load test.
- Silo makes its posters ahead of time, in every size that it needs, during the scan and after it. That's included in its scan's processor time, and it's why its posters are ready the first time they're requested.
- Silo's container has PostgreSQL and Redis in it, as its makers' setup does. Both are included in its memory and processor time.
- With fewer than 8 cores, Silo starts to play a transcode once two segments are ready. With 8 or more, it starts after one.
- Silo takes a picture out of each movie that has no poster, when it starts and every 15 minutes. Here, only the movies that are added later have none.
- When only the sound has to be converted, Silo's own app gets a single file instead of HLS. Here every server is asked for HLS.

All settings were the default ones.

`results.jsonl` has every measurement, and `summary.json` and `results.csv` have the numbers above. `report.html` is the same report as a page that you can download and open.
