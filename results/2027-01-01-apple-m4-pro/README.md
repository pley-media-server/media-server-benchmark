# Apple M4 Pro, 2027-01-01

Emby, Jellyfin, Plex, Pley, Silo: one at a time, each with 4 cores and 4 GB of memory, in 1 round. Method 1.

> One quick round, for a first look. The benchmark's commit is older than the public repository.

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
| First start | 0.95 s | 4.68 s | 0.91 s | 0.22 s | 5.52 s |
| Restart, no library yet | 0.59 s | 2.73 s | 0.12 s | 0.08 s | 0.81 s |
| Restart with a library | 0.62 s | 2.74 s | 0.15 s | 0.08 s | 0.83 s |
| Restart until a movie plays | 1.03 s | 3.42 s | 0.44 s | 0.18 s | 0.97 s |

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
| First title listed | 0.26 s \* | 0.30 s | 0.26 s | 0.26 s | 1.18 s |
| All titles listed | 1.53 s \* | 0.30 s | 1 min 49 s | 0.54 s | 3.94 s |
| Scan finished | 2.94 s \* | 12.0 s \* | 1 min 53 s \* | 0.54 s | 3.94 s \* |
| Scan and background work | 2.94 s \* | 12.3 s \* | 1 min 54 s \* | 0.60 s | 13.1 s \* |
| Processor time for a scan | 4.93 s \* | 18 s \* | 158 s \* | 1.52 s | 29 s \* |
| Rescan, nothing changed | 0.24 s | 0.59 s | 0.09 s | 0.05 s | 2.01 s |
| Processor time for a rescan | 0.14 s | 0.54 s | 0.08 s | 0.05 s | 0.28 s |
| New movies added | 0.25 s | 0.62 s | 6.67 s | 0.06 s | 0.36 s |

\* Emby: other programs were using the processor during this test, which can make a result worse.<br>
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
| Home page | 2.7 ms | 33 ms | 2.3 ms | 2.8 ms | 3.2 ms |
| First 100 movies | 1.9 ms | 8.0 ms | 5.6 ms | 0.9 ms | 3.2 ms |
| 100 movies, far down | 1.2 ms | 6.1 ms | 2.4 ms | 0.5 ms | 2.0 ms |
| Movie page | 0.4 ms | 5.3 ms | 0.9 ms | 1.2 ms | 1.0 ms |
| Season page | 0.3 ms | 5.1 ms | 1.6 ms | 0.6 ms | 3.2 ms |
| Search | 1.7 ms | 7.7 ms | 5.2 ms | 0.7 ms | 4.6 ms |
| Posters, first time | 447 ms | 541 ms | 333 ms | 165 ms | 6.3 ms \* |
| Posters, second time | 6.0 ms | 85 ms | 12 ms | 9.3 ms | 4.7 ms |
| First 100 movies, while transcoding | 3.8 ms | 34 ms | 16 ms | 4.6 ms | 12 ms |
| Movie page, while transcoding | 2.4 ms | 27 ms | 1.9 ms | 10 ms | 6.2 ms |
| Movie lists per second | 1,385/s | 341/s | 155/s | 2,237/s | 797/s |
| Movie pages per second | 10,813/s | 479/s | 962/s | 2,285/s | 2,472/s |
| Processor time for 1,000 movie lists | 2.21 s | 10 s | 23 s | 1.19 s | 4.62 s |
| Processor time for 1,000 movie pages | 0.33 s | 7.10 s | 3.81 s | 0.96 s | 1.48 s |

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
| Original file: first picture | 7.3 ms<br><sub>7.0 to 9.5 ms</sub> | 29 ms<br><sub>19 to 31 ms</sub> | 11 ms<br><sub>10 to 12 ms</sub> | 8.7 ms<br><sub>8.6 to 9.0 ms</sub> | 32 ms<br><sub>29 to 40 ms</sub> |
| Original file: resume | 10 ms<br><sub>8.7 to 14 ms</sub> | 36 ms<br><sub>33 to 36 ms</sub> | 15 ms<br><sub>14 to 17 ms</sub> | 10 ms<br><sub>9.3 to 10 ms</sub> | 39 ms<br><sub>35 to 39 ms</sub> |
| Sound converted: first picture | 226 ms<br><sub>177 to 228 ms</sub> | 159 ms<br><sub>157 to 161 ms</sub> | 317 ms<br><sub>315 to 319 ms</sub> | 97 ms<br><sub>97 to 98 ms</sub> | 64 ms<br><sub>64 to 65 ms</sub> |
| Sound converted: 10 seconds ready | 239 ms<br><sub>230 to 287 ms</sub> | 264 ms<br><sub>169 to 267 ms</sub> | 317 ms<br><sub>315 to 319 ms</sub> | 163 ms<br><sub>162 to 164 ms</sub> | 112 ms<br><sub>111 to 113 ms</sub> |
| Sound converted: skip ahead | 198 ms<br><sub>184 to 205 ms</sub> | 432 ms<br><sub>431 to 526 ms</sub> | 312 ms<br><sub>305 to 312 ms</sub> | 63 ms<br><sub>58 to 73 ms</sub> | 48 ms<br><sub>47 to 49 ms</sub> |
| Sound converted: resume | 234 ms<br><sub>181 to 239 ms</sub> | 595 ms<br><sub>584 to 695 ms</sub> | 317 ms<br><sub>305 to 324 ms</sub> | 101 ms<br><sub>98 to 107 ms</sub> | 72 ms<br><sub>58 to 82 ms</sub> |
| 1080p to 720p: first picture | 428 ms<br><sub>420 to 431 ms</sub> | 664 ms<br><sub>663 to 675 ms</sub> | 480 ms<br><sub>477 to 484 ms</sub> | 328 ms<br><sub>311 to 334 ms</sub> | 695 ms<br><sub>650 to 712 ms</sub> |
| 1080p to 720p: 10 seconds ready | 1.09 s<br><sub>1.08 to 1.09 s</sub> | 1.30 s<br><sub>1.30 to 1.31 s</sub> | 1.29 s<br><sub>1.19 to 1.29 s</sub> | 0.98 s<br><sub>0.96 to 0.99 s</sub> | 1.31 s<br><sub>1.28 to 1.35 s</sub> |
| 1080p to 720p: skip ahead | 0.58 s<br><sub>0.53 to 0.62 s</sub> | 1.06 s<br><sub>0.96 to 1.06 s</sub> | 0.51 s<br><sub>0.51 to 0.60 s</sub> | 0.39 s<br><sub>0.35 to 0.42 s</sub> | 0.43 s<br><sub>0.40 to 0.50 s</sub> |
| 1080p to 720p: resume | 0.42 s<br><sub>0.42 to 0.54 s</sub> | 1.77 s<br><sub>1.76 to 1.86 s</sub> | 0.48 s<br><sub>0.47 to 0.68 s</sub> | 0.38 s<br><sub>0.35 to 0.44 s</sub> | 0.65 s<br><sub>0.63 to 0.77 s</sub> |
| 4K HDR to 1080p: first picture | 2.11 s †<br><sub>2.11 to 2.17 s</sub> | 2.50 s<br><sub>2.49 to 2.52 s</sub> | 0.73 s †<br><sub>0.72 to 0.73 s</sub> | 0.87 s<br><sub>0.84 to 0.88 s</sub> | 1.53 s<br><sub>1.53 to 1.56 s</sub> |
| 4K HDR to 1080p: 10 seconds ready | 6.94 s †<br><sub>6.93 to 6.95 s</sub> | 5.47 s<br><sub>5.46 to 5.71 s</sub> | 3.77 s †<br><sub>3.76 to 3.78 s</sub> | 3.09 s<br><sub>3.08 to 3.12 s</sub> | 3.44 s<br><sub>3.43 to 3.46 s</sub> |
| 4K HDR to 1080p: skip ahead | 3.31 s †<br><sub>2.95 to 3.93 s</sub> | 3.45 s<br><sub>3.37 to 3.64 s</sub> | 1.41 s †<br><sub>1.21 to 1.91 s</sub> | 1.17 s<br><sub>1.14 to 1.60 s</sub> | 1.34 s<br><sub>1.33 to 1.89 s</sub> |
| 4K HDR to 1080p: resume | 3.49 s †<br><sub>2.76 to 3.92 s</sub> | 6.23 s<br><sub>5.62 to 10.70 s</sub> | 1.64 s †<br><sub>1.43 to 1.93 s</sub> | 1.49 s<br><sub>1.17 to 1.51 s</sub> | 2.26 s<br><sub>1.88 to 2.29 s</sub> |

† Emby: HDR conversion isn't available without Emby Premiere, so don't compare this result.<br>
† Plex: HDR conversion isn't available without Plex Pass, so don't compare this result.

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
| Original file: total speed | 12.35 GB/s | 3.66 GB/s | 6.41 GB/s | 13.04 GB/s | 13.68 GB/s |
| Original file: processor time per GB | 0.27 s | 0.89 s | 3.13 s | 0.23 s | 0.17 s |
| Sound converted: speed, 1 stream | 76.2× | 254× | 87.9× | 129× | 289× |
| Sound converted: speed, 4 streams | 73.8× | 150× | 66.2× | 94.3× | 188× |
| Sound converted: processor time, 1 stream | 0.81 s | 0.43 s | 0.84 s | 0.65 s | 0.36 s |
| Sound converted: processor time, 4 streams | 0.83 s | 0.38 s | 0.84 s | 0.59 s | 0.31 s |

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
| 1080p to 720p: speed, 1 stream | 13.7× | 13.8× | 12.8× | 9.1× | 9.4× |
| 1080p to 720p: speed, 2 streams | 7.8× | 7.3× | 7.9× | 4.5× \* | 4.7× |
| 1080p to 720p: processor time, 1 stream | 15 s | 16 s | 15 s | 25 s | 25 s |
| 1080p to 720p: processor time, 2 streams | 15 s | 17 s | 15 s | 26 s \* | 26 s |
| 4K HDR to 1080p: speed, 1 stream | 1.8× † | 2.9× | 3.0× † | 3.5× \* | 3.3× |
| 4K HDR to 1080p: speed, 2 streams | 0.9× † | 1.4× | 1.5× † | 1.8× \* | 1.7× |
| 4K HDR to 1080p: processor time, 1 stream | 128 s † | 81 s | 79 s † | 65 s \* | 70 s |
| 4K HDR to 1080p: processor time, 2 streams | 143 s † | 86 s | 81 s † | 69 s \* | 75 s |
| Picture quality at 720p | 87.6<br><sub>at 2.5 Mbit/s</sub> | 88.0<br><sub>at 2.3 Mbit/s</sub> | 87.5<br><sub>at 2.5 Mbit/s</sub> | 90.7<br><sub>at 3.6 Mbit/s</sub> | 92.5<br><sub>at 2.9 Mbit/s</sub> |
| Picture quality, weakest moments | 83.6 | 84.7 | 83.5 | 87.8 | 90.1 |

† Emby: HDR conversion isn't available without Emby Premiere, so don't compare this result.<br>
† Plex: HDR conversion isn't available without Plex Pass, so don't compare this result.<br>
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
| Memory at rest | 248 MB | 340 MB | 39 MB | 225 MB | 212 MB |
| Peak memory: library scan | 242 MB | 574 MB | 392 MB | 103 MB | 604 MB |
| Peak memory: many movie lists | 250 MB | 355 MB | 61 MB | 275 MB | 668 MB |
| Peak memory: many movie pages | 246 MB | 361 MB | 48 MB | 261 MB | 646 MB |
| Peak memory: original file | 198 MB | 235 MB | 155 MB | 165 MB | 344 MB |
| Peak memory: sound converted, 1 stream | 206 MB | 300 MB | 64 MB | 186 MB | 368 MB |
| Peak memory: sound converted, 4 streams | 231 MB | 454 MB | 84 MB | 221 MB | 440 MB |
| Peak memory: 1080p to 720p, 1 stream | 365 MB | 469 MB | 221 MB | 328 MB | 560 MB |
| Peak memory: 1080p to 720p, 2 streams | 527 MB | 654 MB | 385 MB | 574 MB | 775 MB |
| Peak memory: 4K HDR to 1080p, 1 stream | 851 MB † | 944 MB | 714 MB † | 751 MB | 858 MB |
| Peak memory: 4K HDR to 1080p, 2 streams | 1.50 GB † | 1.65 GB | 1.37 GB † | 1.37 GB | 1.27 GB |
| Processor at rest | 0.1% | 0.1% | 0.6% | 0.2% | 1.6% |
| Cores used: library scan | 1.68 \* | 1.47 | 1.39 | 2.52 | 2.23 |
| Cores used: many movie lists | 3.05 | 3.46 | 3.57 | 2.66 | 3.67 |
| Cores used: many movie pages | 3.58 | 3.40 | 3.66 | 2.19 | 3.66 |
| Cores used: original file | 3.29 | 3.26 | 3.35 | 3.01 | 2.30 |
| Cores used: sound converted, 1 stream | 1.02 | 1.84 | 1.23 | 1.40 | 1.75 |
| Cores used: sound converted, 4 streams | 3.99 | 3.96 | 3.76 | 4.00 | 3.98 |
| Cores used: 1080p to 720p, 1 stream | 3.36 | 3.70 | 3.10 | 3.78 | 3.87 |
| Cores used: 1080p to 720p, 2 streams | 3.92 | 3.96 | 3.94 | 3.96 | 3.99 |
| Cores used: 4K HDR to 1080p, 1 stream | 3.89 † | 3.89 | 3.91 † | 3.77 | 3.91 |
| Cores used: 4K HDR to 1080p, 2 streams | 3.99 † | 3.99 | 3.99 † | 3.99 | 3.99 |
| Data on disk | 10 MB | 11 MB | 171 MB | 5.6 MB | 492 MB |
| Install size | 518 MB | 1.30 GB | 532 MB | 796 MB | 2.91 GB |
| Read from disk by a scan | 365 MB | 538 MB | 566 MB | 457 MB | 703 MB |
| Written to disk by a scan | 149 MB | 269 MB | 380 MB | 2.6 MB | 424 MB |

† Emby: HDR conversion isn't available without Emby Premiere, so don't compare this result.<br>
† Plex: HDR conversion isn't available without Plex Pass, so don't compare this result.<br>
\* Emby: other programs were using the processor during this test, which can make a result worse.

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
| Sound converted | Emby | 1920 × 1080 | h264 | aac, 2 channels | 8.4 Mbit/s | as requested |
| Sound converted | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | 8.3 Mbit/s | as requested |
| Sound converted | Plex | 1920 × 1080 | h264 | aac, 2 channels | 9.5 Mbit/s | as requested |
| Sound converted | Pley | 1920 × 1080 | h264 | aac, 2 channels | 8.5 Mbit/s | as requested |
| Sound converted | Silo | 1920 × 1080 | h264 | aac, 2 channels | 8.2 Mbit/s | as requested |
| 1080p to 720p | Emby | 1280 × 720 | h264 | aac, 2 channels | 2.5 Mbit/s | as requested |
| 1080p to 720p | Jellyfin | 1280 × 720 | h264 | aac, 2 channels | 2.3 Mbit/s | as requested |
| 1080p to 720p | Plex | 1280 × 720 | h264 | aac, 2 channels | 2.5 Mbit/s | as requested |
| 1080p to 720p | Pley | 1280 × 720 | h264 | aac, 2 channels | 3.6 Mbit/s | as requested |
| 1080p to 720p | Silo | 1280 × 720 | h264 | aac, 2 channels | 2.9 Mbit/s | as requested |
| 4K HDR to 1080p | Emby | 1920 × 1080 | h264 | aac, 2 channels | 4.3 Mbit/s | HDR conversion isn't available without Emby Premiere |
| 4K HDR to 1080p | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | 6.6 Mbit/s | as requested |
| 4K HDR to 1080p | Plex | 1920 × 1080 | h264 | aac, 2 channels | 5.3 Mbit/s | HDR conversion isn't available without Plex Pass |
| 4K HDR to 1080p | Pley | 1920 × 1080 | h264 | aac, 2 channels | 11.2 Mbit/s | as requested |
| 4K HDR to 1080p | Silo | 1920 × 1080 | h264 | aac, 2 channels | 10.7 Mbit/s | as requested |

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
| **Library** | 500 generated videos |
| **Test movies** | generated ones, 4 minutes |
| **Rounds** | 1 |
| **Command** | ./bench run -p quick |
| **Run** | 2027-01-01 |
| **Benchmark** | version 0.1.0, commit 72ab642, method 1 |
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
- **The computer**: other programs were using more than 2 of its cores, so these servers may be faster than shown. Emby: scan.
- **The computer**: its disk was several times slower than usual for a small write, as when other programs, or the server itself, write a lot. These servers may be faster than shown. Jellyfin: playback (sound converted), sound converted with 4 streams; Plex: sound converted with 4 streams.
- **One round**: only large differences mean something. Three rounds show which of the small ones are real.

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

Settings that were changed:

```json
{
  "rounds": 1,
  "library": {
    "videos": 500
  },
  "browsing": {
    "requests": 20,
    "seconds": 4
  },
  "films": {
    "source": "generated",
    "minutes": 4
  },
  "playback": {
    "runs": 3
  },
  "streaming": {
    "seconds": 4
  },
  "transcoding": {
    "streams": [
      1,
      2
    ],
    "seconds": 8
  },
  "idle": {
    "settle": 30,
    "seconds": 15
  }
}
```

`results.jsonl` has every measurement, and `summary.json` and `results.csv` have the numbers above. `report.html` is the same report as a page that you can download and open.
