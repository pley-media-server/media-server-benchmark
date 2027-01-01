# Apple M4 Pro, 2027-01-01

Emby, Jellyfin, Plex, Pley, Silo: one at a time, each with 4 cores and 4 GB of memory, in 1 round. Method 1.

> One quick round on a quiet Mac. The benchmark's commit is from before this repository was public.

## At a glance

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/glance-dark.svg">
  <img src="charts/glance-light.svg" alt="At a glance" width="100%">
</picture>

## Titles listed during the scan

What each server says it has, in the first round.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/titles-dark.svg">
  <img src="charts/titles-light.svg" alt="Titles listed during the scan" width="100%">
</picture>

## The wait for the first picture

From pressing Play.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/playback-dark.svg">
  <img src="charts/playback-light.svg" alt="The wait for the first picture" width="100%">
</picture>

## Transcoding speed

How many times faster than it is watched, in software.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/transcoding-dark.svg">
  <img src="charts/transcoding-light.svg" alt="Transcoding speed" width="100%">
</picture>

## What each server uses

Memory, processor and disk. The table below has all of it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/resources-dark.svg">
  <img src="charts/resources-light.svg" alt="What each server uses" width="100%">
</picture>

## Every figure

Medians, with the lowest and the highest in small. † can't be compared with the others, and \* has to be read with its note, under the table.

### Starting

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| First start | 0.95 s | 4.68 s | 0.91 s | 0.22 s | 5.52 s |
| Start after that | 0.59 s | 2.73 s | 0.12 s | 0.08 s | 0.81 s |
| Start with its library | 0.62 s | 2.74 s | 0.15 s | 0.08 s | 0.83 s |
| Until it plays | 1.03 s | 3.42 s | 0.44 s | 0.18 s | 0.97 s |

<details>
<summary>How this is measured, and what to watch for</summary>

From the moment that Docker says the container started to the first answer of a server that is ready. It is asked every 5 ms, and one that says it is still loading isn't ready. After the start with its library, the same client then signs in, looks for a film, and asks for it until it plays.

- Each start is measured once a round, so one slow read from the disk shows.
- The first start makes a server's database and its keys. Nobody waits for that twice.
- Some servers answer before they are fully ready, and others only after. “Until it plays” is the same for all.
- The start with its library is the one that people have after a restart. An update can also change the database, and a much larger library can take longer.
</details>

### Library

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| First title listed | 0.26 s | 0.30 s | 0.26 s | 0.26 s | 1.18 s |
| All titles listed | 1.53 s | 0.30 s | 1 min 49 s | 0.54 s | 3.94 s |
| Scan finished | 2.94 s | 12.0 s | 1 min 53 s | 0.54 s | 3.94 s |
| Background work finished | 2.94 s | 12.3 s | 1 min 54 s | 0.60 s | 13.1 s |
| Processor time of the scan | 4.93 s | 18 s | 158 s | 1.52 s | 29 s |
| Scan with nothing changed | 0.24 s | 0.59 s | 0.09 s | 0.05 s | 2.01 s |
| Processor time of that | 0.14 s | 0.54 s | 0.08 s | 0.05 s | 0.28 s |
| New movies | 0.25 s | 0.62 s | 6.67 s | 0.06 s | 0.36 s |

<details>
<summary>How this is measured, and what to watch for</summary>

From when the scan starts: as the first library is added, or for a server that has to be asked to scan, when it is. Titles are counted until the server has every video. The scan is finished when the server says so and knows the codec of the first 100 movies and the first 100 episodes, or of an episode its length where a server's list has no codec. Its background work is finished once it uses less than 12% of a core for 4 seconds. It is followed for 5 minutes, and what takes longer is named.

A scan with nothing changed can be over before anyone could ask. Its end is when the server last used a third of a core for 20 ms, or when it says that it is done where that is later.

- The made videos are 20 seconds long and on a fast disk. A scan reads a little of each file however long it is, but a slow disk or a network share takes most of the time of any scan, and makes the servers more alike.
- Most of them are H.264 and HEVC in MKV and MP4, as in most libraries, and a few are AV1, TS and AVI. A server can read one kind much faster than another, so a library of old or rare files gives other figures.
- Online metadata is off. In most homes it takes longer than the scan.
- Servers do different things in a scan, and not all of it can be turned off: Plex takes pictures out of every video, Silo makes its posters in every size, and Jellyfin makes blurred stand-ins for them. Look at “What's special about these servers” and at the posters' figures too.
- How many files a server reads at once can depend on its cores. With more of them, results can differ.
- Most servers list a title before they have read its file, so all titles listed isn't yet a finished scan.
- A server is asked for its count less often the longer the scan takes, so a long scan's times are right to about 3%. Asking takes up to about 3% of a core of the scan's processor time.
- On macOS and Windows, Docker runs in a virtual machine, and the computer itself can have its disk in memory.
- New movies are found by a scan that is asked for. How soon a server sees them by itself isn't measured.
</details>

### Browsing

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Home | 2.7 ms | 33 ms | 2.3 ms | 2.8 ms | 3.2 ms |
| 100 movies by title | 1.9 ms | 8.0 ms | 5.6 ms | 0.9 ms | 3.2 ms |
| 100 movies by title, far down | 1.2 ms | 6.1 ms | 2.4 ms | 0.5 ms | 2.0 ms |
| A movie's page | 0.4 ms | 5.3 ms | 0.9 ms | 1.2 ms | 1.0 ms |
| A season's episodes | 0.3 ms | 5.1 ms | 1.6 ms | 0.6 ms | 3.2 ms |
| Search | 1.7 ms | 7.7 ms | 5.2 ms | 0.7 ms | 4.6 ms |
| Posters, first time | 447 ms | 541 ms | 333 ms | 165 ms | 6.3 ms \* |
| Posters after that | 6.0 ms | 85 ms | 12 ms | 9.3 ms | 4.7 ms |
| 100 movies by title, while it transcodes | 3.8 ms | 34 ms | 16 ms | 4.6 ms | 12 ms |
| A movie's page, while it transcodes | 2.4 ms | 27 ms | 1.9 ms | 10 ms | 6.2 ms |
| Many at once: movies | 1,385/s | 341/s | 155/s | 2,237/s | 797/s |
| Many at once: movies' pages | 10,813/s | 479/s | 962/s | 2,285/s | 2,472/s |
| Processor time of 1,000 of those: movies | 2.21 s | 10 s | 23 s | 1.19 s | 4.62 s |
| Processor time of 1,000 of those: movies' pages | 0.33 s | 7.10 s | 3.81 s | 0.96 s | 1.48 s |

\* Silo: posters are made ahead, during the scan and after it, and not when they are first asked for.

<details>
<summary>How this is measured, and what to watch for</summary>

The same questions to each server's own API: its libraries and everything on the home page, 100 movies by title, a movie, a season's episodes, and the movies and shows with a word. They are asked as its web app asks them where that is known: compressed, and where a page takes several requests, the first alone and the others over 6 connections.

Each movie, season and word is asked for once, as a server that remembers its last answer would otherwise be measured by that. The home page and the first 100 movies are asked for again and again, as people open them. Then pages are opened while two films are transcoded, with movies that weren't opened yet, and by many connections at once.

- This is the server's part of the wait. Its app then has to draw the page, which often takes longer.
- All of these servers answer most pages faster than anyone can notice. Differences count with larger libraries, slower computers and more people.
- Apps load their lists in different ways: most ask for about 100 titles at a time, and Pley's asks for 300 and then for all the others at once. 100 is asked of each here.
- Servers put more or less into an answer, and have more or fewer rows on their home page. Silo's fills three of its rows at first, and the others as one scrolls.
- A movie's page is its details and files. Similar titles and extras, which some apps ask for beside them, aren't in it.
- The account has watched nothing. A home with years of history asks more of a server.
- Posters are small pictures that the server makes from larger ones, in the format and quality that it picks for Chrome, so some are twice as many bytes as others. They are 300 pixels wide, and Pley's 320, the next size that it makes. One that made them during its scan only has to send them.
- Many at once is far more than a household asks for. It shows what is left for a small computer.
</details>

### Playback

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Played as it is: first picture | 7.3 ms<br><sub>7.0 ms to 9.5 ms</sub> | 29 ms<br><sub>19 ms to 31 ms</sub> | 11 ms<br><sub>10 ms to 12 ms</sub> | 8.7 ms<br><sub>8.6 ms to 9.0 ms</sub> | 32 ms<br><sub>29 ms to 40 ms</sub> |
| Played as it is: resumed in the middle | 10 ms<br><sub>8.7 ms to 14 ms</sub> | 36 ms<br><sub>33 ms to 36 ms</sub> | 15 ms<br><sub>14 ms to 17 ms</sub> | 10 ms<br><sub>9.3 ms to 10 ms</sub> | 39 ms<br><sub>35 ms to 39 ms</sub> |
| Sound converted: first picture | 226 ms<br><sub>177 ms to 228 ms</sub> | 159 ms<br><sub>157 ms to 161 ms</sub> | 317 ms<br><sub>315 ms to 319 ms</sub> | 97 ms<br><sub>97 ms to 98 ms</sub> | 64 ms<br><sub>64 ms to 65 ms</sub> |
| Sound converted: 10 seconds loaded | 239 ms<br><sub>230 ms to 287 ms</sub> | 264 ms<br><sub>169 ms to 267 ms</sub> | 317 ms<br><sub>315 ms to 319 ms</sub> | 163 ms<br><sub>162 ms to 164 ms</sub> | 112 ms<br><sub>111 ms to 113 ms</sub> |
| Sound converted: after a jump | 198 ms<br><sub>184 ms to 205 ms</sub> | 432 ms<br><sub>431 ms to 526 ms</sub> | 312 ms<br><sub>305 ms to 312 ms</sub> | 63 ms<br><sub>58 ms to 73 ms</sub> | 48 ms<br><sub>47 ms to 49 ms</sub> |
| Sound converted: resumed in the middle | 234 ms<br><sub>181 ms to 239 ms</sub> | 595 ms<br><sub>584 ms to 695 ms</sub> | 317 ms<br><sub>305 ms to 324 ms</sub> | 101 ms<br><sub>98 ms to 107 ms</sub> | 72 ms<br><sub>58 ms to 82 ms</sub> |
| 1080p to 720p: first picture | 428 ms<br><sub>420 ms to 431 ms</sub> | 664 ms<br><sub>663 ms to 675 ms</sub> | 480 ms<br><sub>477 ms to 484 ms</sub> | 328 ms<br><sub>311 ms to 334 ms</sub> | 695 ms<br><sub>650 ms to 712 ms</sub> |
| 1080p to 720p: 10 seconds loaded | 1,088 ms<br><sub>1,080 ms to 1,091 ms</sub> | 1,305 ms<br><sub>1,304 ms to 1,314 ms</sub> | 1,288 ms<br><sub>1,194 ms to 1,294 ms</sub> | 977 ms<br><sub>961 ms to 990 ms</sub> | 1,307 ms<br><sub>1,276 ms to 1,351 ms</sub> |
| 1080p to 720p: after a jump | 578 ms<br><sub>528 ms to 617 ms</sub> | 1,059 ms<br><sub>960 ms to 1,060 ms</sub> | 512 ms<br><sub>510 ms to 605 ms</sub> | 389 ms<br><sub>354 ms to 422 ms</sub> | 426 ms<br><sub>401 ms to 498 ms</sub> |
| 1080p to 720p: resumed in the middle | 421 ms<br><sub>420 ms to 545 ms</sub> | 1,766 ms<br><sub>1,763 ms to 1,857 ms</sub> | 479 ms<br><sub>474 ms to 682 ms</sub> | 376 ms<br><sub>346 ms to 438 ms</sub> | 648 ms<br><sub>634 ms to 767 ms</sub> |
| 4K HDR to 1080p: first picture | 2,109 ms †<br><sub>2,109 ms to 2,167 ms</sub> | 2,504 ms<br><sub>2,491 ms to 2,519 ms</sub> | 731 ms †<br><sub>723 ms to 734 ms</sub> | 866 ms<br><sub>844 ms to 876 ms</sub> | 1,534 ms<br><sub>1,532 ms to 1,562 ms</sub> |
| 4K HDR to 1080p: 10 seconds loaded | 6,943 ms †<br><sub>6,934 ms to 6,953 ms</sub> | 5,471 ms<br><sub>5,464 ms to 5,709 ms</sub> | 3,766 ms †<br><sub>3,757 ms to 3,776 ms</sub> | 3,088 ms<br><sub>3,082 ms to 3,124 ms</sub> | 3,442 ms<br><sub>3,435 ms to 3,464 ms</sub> |
| 4K HDR to 1080p: after a jump | 3,306 ms †<br><sub>2,952 ms to 3,932 ms</sub> | 3,446 ms<br><sub>3,366 ms to 3,639 ms</sub> | 1,408 ms †<br><sub>1,208 ms to 1,911 ms</sub> | 1,167 ms<br><sub>1,144 ms to 1,602 ms</sub> | 1,341 ms<br><sub>1,333 ms to 1,892 ms</sub> |
| 4K HDR to 1080p: resumed in the middle | 3,492 ms †<br><sub>2,764 ms to 3,920 ms</sub> | 6,233 ms<br><sub>5,618 ms to 10,701 ms</sub> | 1,638 ms †<br><sub>1,434 ms to 1,935 ms</sub> | 1,493 ms<br><sub>1,173 ms to 1,514 ms</sub> | 2,263 ms<br><sub>1,884 ms to 2,288 ms</sub> |

† Emby: HDR conversion isn't available without Emby Premiere.<br>
† Plex: HDR conversion isn't available without Plex Pass.

<details>
<summary>How this is measured, and what to watch for</summary>

From the request that starts a playback until the client has what its first picture takes: the first 2 MB of a file, or the playlists and the first segment of a stream. Then until 10 seconds of film are there, after a jump to a place far ahead, and when a film is resumed in its middle.

- The player's own work isn't in it: decoding and drawing can take longer than these waits.
- Servers make segments of different lengths, and a short first one is there sooner. 10 seconds loaded is nearly the same for all: whole segments are loaded, so it can be a few seconds more where those are long.
- The client plays only what a browser does. Many apps on TVs play HEVC, HDR, MKV and AC-3 as they are, and need none of these conversions.
- Whether a jump lands at the right second isn't looked at. That what comes is the piece that the server lists for it is.
- Every server is asked for HLS, so that one client can play from all. The apps of some would use DASH or a single file where they can.
- The network has no delay. Far from home, each request that a server needs before the first picture costs a round trip more.
- The films are in the system's memory already, so a disk that has to wake up isn't part of it.
- The very first playback of each kind isn't counted. It is in results.jsonl.
- Some servers only convert 4K HDR's colors with a paid plan, which the tests don't have.
</details>

### Streaming

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| The film as it is | 12.35 GB/s | 3.66 GB/s | 6.41 GB/s | 13.04 GB/s | 13.68 GB/s |
| Processor time of that | 0.27 s | 0.89 s | 3.13 s | 0.23 s | 0.17 s |
| Sound converted, 1 stream: speed | 76.2× | 254× | 87.9× | 129× | 289× |
| Sound converted, 4 streams: speed | 73.8× | 150× | 66.2× | 94.3× | 188× |
| Sound converted, 1 stream: processor time | 0.81 s | 0.43 s | 0.84 s | 0.65 s | 0.36 s |
| Sound converted, 4 streams: processor time | 0.83 s | 0.38 s | 0.84 s | 0.59 s | 0.31 s |

<details>
<summary>How this is measured, and what to watch for</summary>

Eight viewers read the film in pieces of 8 MB as fast as they can. Then the video is sent as it is and only the sound converted, loaded as fast as it is made. Speed and processor time are counted from the first segment to the last one that came in some seconds, and speed is that of the viewer who gets the least.

- Every server sends a file faster than any home network carries it. Its processor time is what counts.
- With only the sound converted, a stream is far faster than anyone needs. Its processor time says more.
- At home, some servers slow a stream down once it is some minutes ahead of its viewer. That is off here.
</details>

### Transcoding

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| 1080p to 720p, 1 stream: speed | 13.7× | 13.8× | 12.8× | 9.1× | 9.4× |
| 1080p to 720p, 2 streams: speed | 7.8× | 7.3× | 7.9× | 4.5× | 4.7× |
| 1080p to 720p, 1 stream: processor time | 15 s | 16 s | 15 s | 25 s | 25 s |
| 1080p to 720p, 2 streams: processor time | 15 s | 17 s | 15 s | 26 s | 26 s |
| 4K HDR to 1080p, 1 stream: speed | 1.8× † | 2.9× | 3.0× † | 3.5× | 3.3× |
| 4K HDR to 1080p, 2 streams: speed | 0.9× † | 1.4× | 1.5× † | 1.8× | 1.7× |
| 4K HDR to 1080p, 1 stream: processor time | 128 s † | 81 s | 79 s † | 65 s | 70 s |
| 4K HDR to 1080p, 2 streams: processor time | 143 s † | 86 s | 81 s † | 69 s | 75 s |
| Picture quality at 720p | 87.6<br><sub>at 2.5 Mbit/s</sub> | 88.0<br><sub>at 2.3 Mbit/s</sub> | 87.5<br><sub>at 2.5 Mbit/s</sub> | 90.7<br><sub>at 3.6 Mbit/s</sub> | 92.5<br><sub>at 2.9 Mbit/s</sub> |
| Its worst moments | 83.6 | 84.7 | 83.5 | 87.8 | 90.1 |

† Emby: HDR conversion isn't available without Emby Premiere.<br>
† Plex: HDR conversion isn't available without Plex Pass.

<details>
<summary>How this is measured, and what to watch for</summary>

Streams are loaded as fast as they are made. Speed is how much film the viewer who gets the least has for each second, from the first segment to the last one that came in some seconds: 1× just keeps up, and below that the film stops. The same stream's first minute is then compared with the film by VMAF, which says how close the picture is to it.

- All of it is done by the processor. With a graphics chip results can differ, and some servers only use one with a paid plan.
- Each server picks its own encoder settings, and some change them while a film plays. A faster one may give a worse picture, or use more of the bitrate: look at speed, quality and bitrate together.
- The quality is of one film at 720p. Of 4K HDR it isn't measured. Made films are simpler than real ones, and the figures of the two can't be compared.
- A hatched figure is of a stream that wasn't what was asked for, and so of other work.
- No subtitles are drawn into the picture, which many real transcodes are for.
</details>

### Resources

|  | Emby | Jellyfin | Plex | Pley | Silo |
|---|---|---|---|---|---|
| Memory at rest | 248 MB | 340 MB | 39 MB | 225 MB | 212 MB |
| Peak memory: the scan | 242 MB | 574 MB | 392 MB | 103 MB | 604 MB |
| Peak memory: many ask for movies | 250 MB | 355 MB | 61 MB | 275 MB | 668 MB |
| Peak memory: many open a movie's page | 246 MB | 361 MB | 48 MB | 261 MB | 646 MB |
| Peak memory: sending a film as it is | 198 MB | 235 MB | 155 MB | 165 MB | 344 MB |
| Peak memory: sound converted, 1 stream | 206 MB | 300 MB | 64 MB | 186 MB | 368 MB |
| Peak memory: sound converted, 4 streams | 231 MB | 454 MB | 84 MB | 221 MB | 440 MB |
| Peak memory: 1080p to 720p, 1 stream | 365 MB | 469 MB | 221 MB | 328 MB | 560 MB |
| Peak memory: 1080p to 720p, 2 streams | 527 MB | 654 MB | 385 MB | 574 MB | 775 MB |
| Peak memory: 4K HDR to 1080p, 1 stream | 851 MB † | 944 MB | 714 MB † | 751 MB | 858 MB |
| Peak memory: 4K HDR to 1080p, 2 streams | 1.50 GB † | 1.65 GB | 1.37 GB † | 1.37 GB | 1.27 GB |
| Processor at rest | 0.1% | 0.1% | 0.6% | 0.2% | 1.6% |
| Cores in use: the scan | 1.68 | 1.47 | 1.39 | 2.52 | 2.23 |
| Cores in use: many ask for movies | 3.05 | 3.46 | 3.57 | 2.66 | 3.67 |
| Cores in use: many open a movie's page | 3.58 | 3.40 | 3.66 | 2.19 | 3.66 |
| Cores in use: sending a film as it is | 3.29 | 3.26 | 3.35 | 3.01 | 2.30 |
| Cores in use: sound converted, 1 stream | 1.02 | 1.84 | 1.23 | 1.40 | 1.75 |
| Cores in use: sound converted, 4 streams | 3.99 | 3.96 | 3.76 | 4.00 | 3.98 |
| Cores in use: 1080p to 720p, 1 stream | 3.36 | 3.70 | 3.10 | 3.78 | 3.87 |
| Cores in use: 1080p to 720p, 2 streams | 3.92 | 3.96 | 3.94 | 3.96 | 3.99 |
| Cores in use: 4K HDR to 1080p, 1 stream | 3.89 † | 3.89 | 3.91 † | 3.77 | 3.91 |
| Cores in use: 4K HDR to 1080p, 2 streams | 3.99 † | 3.99 | 3.99 † | 3.99 | 3.99 |
| Data on disk | 10 MB | 11 MB | 171 MB | 5.6 MB | 492 MB |
| The server itself on disk | 518 MB | 1.30 GB | 532 MB | 796 MB | 2.91 GB |
| Read from disk by the scan | 365 MB | 538 MB | 566 MB | 457 MB | 703 MB |
| Written to disk by the scan | 149 MB | 269 MB | 380 MB | 2.6 MB | 424 MB |

† Emby: HDR conversion isn't available without Emby Premiere.<br>
† Plex: HDR conversion isn't available without Plex Pass.

<details>
<summary>How this is measured, and what to watch for</summary>

The kernel's own counters of the container, with every process that the server starts: processor time, memory looked at four times a second, and bytes read from and written to the disk. They are taken of scans, of many requests at once, of streams and at rest. At rest is after the library's tests, once its memory hasn't fallen for a while.

- Memory is what the server itself asked for. Files that the system keeps in memory for it aren't counted, as it gives them back; `docker stats` shows some of them. Streams that a server keeps in shared memory are counted.
- So is a database or a program that a server maps into its memory from a file: that isn't counted either.
- The data on disk depends on the posters. Plex and Silo keep copies of them, and real ones are of all sizes.
- A peak shorter than a quarter of a second can be missed.
- Some servers give memory back only many minutes after a scan, which is later than this looks.
- More cores in use isn't worse by itself: work that is done sooner uses more at once. The processor time of a scan or a minute of film says what it costs.
- What runs at night, such as backups and cleaning up, isn't seen, nor is what is written over a day at rest.
- A server with its own database in its container, such as Silo, has that in every figure.
</details>

## What was sent

| Playback | Server | Picture | Video | Sound | Bitrate |  |
|---|---|---|---|---|---|---|
| Played as it is | Emby | 1920 × 1080 | h264 | aac, 2 channels | the file's own | as asked |
| Played as it is | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | the file's own | as asked |
| Played as it is | Plex | 1920 × 1080 | h264 | aac, 2 channels | the file's own | as asked |
| Played as it is | Pley | 1920 × 1080 | h264 | aac, 2 channels | the file's own | as asked |
| Played as it is | Silo | 1920 × 1080 | h264 | aac, 2 channels | the file's own | as asked |
| Sound converted | Emby | 1920 × 1080 | h264 | aac, 2 channels | 8.4 Mbit/s | as asked |
| Sound converted | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | 8.3 Mbit/s | as asked |
| Sound converted | Plex | 1920 × 1080 | h264 | aac, 2 channels | 9.5 Mbit/s | as asked |
| Sound converted | Pley | 1920 × 1080 | h264 | aac, 2 channels | 8.5 Mbit/s | as asked |
| Sound converted | Silo | 1920 × 1080 | h264 | aac, 2 channels | 8.2 Mbit/s | as asked |
| 1080p to 720p | Emby | 1280 × 720 | h264 | aac, 2 channels | 2.5 Mbit/s | as asked |
| 1080p to 720p | Jellyfin | 1280 × 720 | h264 | aac, 2 channels | 2.3 Mbit/s | as asked |
| 1080p to 720p | Plex | 1280 × 720 | h264 | aac, 2 channels | 2.5 Mbit/s | as asked |
| 1080p to 720p | Pley | 1280 × 720 | h264 | aac, 2 channels | 3.6 Mbit/s | as asked |
| 1080p to 720p | Silo | 1280 × 720 | h264 | aac, 2 channels | 2.9 Mbit/s | as asked |
| 4K HDR to 1080p | Emby | 1920 × 1080 | h264 | aac, 2 channels | 4.3 Mbit/s | HDR conversion isn't available without Emby Premiere |
| 4K HDR to 1080p | Jellyfin | 1920 × 1080 | h264 | aac, 2 channels | 6.6 Mbit/s | as asked |
| 4K HDR to 1080p | Plex | 1920 × 1080 | h264 | aac, 2 channels | 5.3 Mbit/s | HDR conversion isn't available without Plex Pass |
| 4K HDR to 1080p | Pley | 1920 × 1080 | h264 | aac, 2 channels | 11.2 Mbit/s | as asked |
| 4K HDR to 1080p | Silo | 1920 × 1080 | h264 | aac, 2 channels | 10.7 Mbit/s | as asked |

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
| **Computer** | Apple M4 Pro, aarch64, Darwin |
| **Docker** | 29.8.2 on OrbStack, 12 cores, 13 GB |
| **Each server** | 4 cores and 4 GB of memory, one at a time |
| **Load generator** | on cores of its own |
| **Tests** | all |
| **Library** | 500 made videos |
| **Films** | generated, 4 minutes |
| **Rounds** | 1 |
| **Command** | ./bench run -p quick |
| **Run** | 2027-01-01 |
| **Benchmark** | version 0.1.0, commit 72ab642, method 1 |
| **Tools** | Python 3.13.18, FFmpeg 9.1, wrk 4.2.0, VMAF 3.0.0 |

## How it was measured

- Every server runs from the image its makers publish, with its own defaults, alone on the same cores and with the same memory. What had to be changed for one of them is listed in each report. Every setting is in its file in msbench/servers.
- Every round starts each from nothing. Every second round goes through them backwards, and each such pair begins with another server.
- The library and the films are the same files for all, and can only be read.
- None reaches the internet but Plex, which downloads the codecs it can't work without.
- The player is the same for all: H.264 up to 1080p and AAC in stereo, in MP4 or HLS. Those that ask are told that it plays MP3 too. No film here has that.
- What some servers do beside a scan and others don't is off where it can be: online metadata, previews for the seek bar, chapter pictures, pictures taken out of videos, loudness, the detection of intros and credits, and watching folders.
- To slow a stream down once it is well ahead of its viewer is off for all. Some do that by default, which saves work at home, and would hide here how fast they can be.
- What measures has cores of its own where Docker has at least two more than a server gets, and talks to a server over Docker's network with nothing between.
- Each server first gets one video of each kind and the films, and plays each of those for a moment, so that what it does only once in its life is over. Before each test of browsing and playback it is waited for until it rests, and after a start for at least half a minute.
- Nothing of the library is in the system's memory before its scan, and all of the films are before they are played.
- Every container has 1 GB of shared memory, where Docker alone would give 64 MB, and no swap.
- Before and after each test, the speed of the servers' cores is measured for about a third of a second, and how long their disk takes for a small write. While the cores are more than 15% slower than usual, or the disk several times, as when another program runs, the next test waits for up to a minute. On macOS and Linux, what other programs use is looked at during the tests too. What was measured while the computer was slow or busy is named in the report.
- Every image is pulled before a run, so each server is in its newest version, or in the one that the settings name.
- Any servers and any tests can be run alone. What a test needs is done for it first, such as the scan before pages are opened. Only compare runs of the same tests: without the library, a server has less in its database while it plays films, and less in its memory.
- Figures are medians of all tries in all rounds. Trust a difference that is in every round and larger than what a server's own figures differ by, which the reports show beside each.

[The methodology](../../docs/METHODOLOGY.md) has the rest. These results were taken with method 1.

In this run:

- **Emby**: 4K HDR to 1080p: HDR conversion isn't available without Emby Premiere, so those figures can't be compared.
- **Plex**: 4K HDR to 1080p: HDR conversion isn't available without Plex Pass, so those figures can't be compared.
- **The computer**: other programs had more than 2 of its cores, so these servers may seem slower than they are: Emby (scan).
- **The computer**: its disk took several times longer than usual for a small write, as when other programs write much. Databases wait for those, so these servers may seem slower than they are: Jellyfin (playback remux, streams remux 4); Plex (streams remux 4).
- **One round**: only large differences say something. With three, it shows which of the small ones come back.

What's special about these servers:

- Emby is tested without Emby Premiere, which converting HDR colors takes. Without it, its 4K HDR streams are made 1080p and stay HDR, which is less work.
- Converting HDR colors in software is off in Emby until someone turns it on. It is on here.
- When two films begin to be transcoded in the same instant soon after Emby started, both can fail for good. Each film is played once before several are played at once, and for the pages that are opened meanwhile they begin in turn. That is so for all servers.
- Jellyfin reads as many files at once as there are cores, less 3: one on the 4 cores that servers have by default. With more cores it reads more at once.
- Converting HDR colors in software is off in Jellyfin until someone turns it on. It is on here.
- When a film is resumed or jumped in, Jellyfin can start its transcode twice: first from the beginning, as the stream's first piece is asked for, which players need before any other, and then at the place.
- Jellyfin makes a small blurred stand-in of each poster during the scan, which no setting turns off.
- Plex reaches the internet, the others don't: it downloads the codecs it reads and transcodes with. The small first library has it do that before anything is timed.
- Plex takes pictures out of every video during its scan, which is most of its scan's time: three of an episode that it doesn't know from online, as all are here, and one of those it does. No setting was found that turns it off. So its scan of a library that it can look up may take less time than here, before what it then downloads.
- Plex works on one movie at a time in a scan, and keeps its own copies of the posters that lie beside the videos.
- Plex is tested without an account, and so without Plex Pass, which converting HDR colors takes. Without it, its 4K HDR streams are made 1080p and stay HDR, which is less work.
- Plex goes on working after it sent a file, with one core and for longer the more that was. It is in its processor time for each GB, and the next test waits for its end.
- Plex's own app plays DASH where it can. Every server is asked for HLS here, which Plex makes in longer pieces.
- Pley's limit of 4 transcodes at once is raised to 32.
- Pley keeps the streams that it makes in memory as long as it slows them down once they are two minutes ahead. That is off here, so they are on its disk, as the other servers' are.
- Pley begins a transcode with faster encoder settings than it goes on with once it is ahead of its viewer. Its speed, its picture and its bitrate are all of a stream from its start.
- Opening a movie's page has Pley read the start of its file and look for its keyframes, in case it is played. That work is in what the page takes. The playback tests don't open the page first.
- Pley looks for shows online, which can't be turned off. Without the internet, as here, that fails at once.
- Silo's limit on requests is turned off: it answers a load test with 429.
- Silo makes its posters in the sizes it needs from the scan on, and goes on with that after the scan: it is in its scan's processor time, and its posters are ready when they are first asked for.
- Silo's container has its own PostgreSQL in it, and Redis, which its makers' setup turns on. Both are in its memory and processor time.
- With fewer than 8 cores, Silo starts a transcode once two pieces of it are made, and with 8 or more once one is.
- Silo takes a picture out of movies that have no poster, when it starts and every 15 minutes. All movies here have one but the new ones.
- Silo's own app gets a film of which only the sound is converted as one file, not as HLS, which every server is asked for here.

Settings other than the default ones:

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

`results.jsonl` has every measurement, `summary.json` and `results.csv` the figures above, and `report.html` is the same report as a page, to download and open.
