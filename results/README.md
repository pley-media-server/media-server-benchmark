# Results

Each was measured by someone on a computer of their own, and added with `./bench add`.
Its page has charts, every figure, the versions and what to keep in mind. They are all on
[the website](https://pley-media-server.github.io/media-server-benchmark/) too.

Compare servers within one result. Two results are of two computers, and often of two
versions of each server; where their method differs, their figures aren't even of the
same thing ([what changed](../docs/METHODOLOGY.md#versions-of-the-method)).

To add yours, [run the benchmark](../README.md#quick-start), then:

```sh
./bench add runs/<date> --note "What a reader should know of this computer"
```

It copies the measurements without the servers' logs and without any folder, title or
address of yours, makes the page, and adds a line to the table below. Look through the
new folder, then open a pull request with it. Add every result you have, and not the
one you like best: three rounds, with other programs closed, are worth the most.

| Date | Computer | Each server had | Library | Tests | Rounds | Versions | Benchmark |
|---|---|---|---|---|---|---|---|
| [2027-01-01](2027-01-01-apple-m4-pro-2/README.md) | Apple M4 Pro | 4 cores, 4 GB | 2,000 generated videos | all | 3 | Emby 4.10.3.0<br>Jellyfin 12.4.0<br>Plex 1.43.6.11212-fa660d0cd<br>Pley 0.2.2<br>Silo 0.24.3 | version 0.1.0, commit 131ac12724df, method 1 |
| [2027-01-01](2027-01-01-apple-m4-pro/README.md) | Apple M4 Pro | 4 cores, 4 GB | 500 generated videos | all | 1 | Emby 4.10.3.0<br>Jellyfin 12.4.0<br>Plex 1.43.6.11212-fa660d0cd<br>Pley 0.2.2<br>Silo 0.24.3 | version 0.1.0, commit 72ab642, method 1 |
