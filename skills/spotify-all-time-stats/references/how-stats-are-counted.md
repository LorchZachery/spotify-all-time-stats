# How the numbers are counted

- **Minutes**: the sum of `ms_played` over every stream, including skips and partial plays, divided by 60,000. Music, podcasts (audio and video) and audiobooks are also reported separately.
- **Song plays**: streams of a song of at least `--min-seconds` (default 30). A 5-second skip is a stream but not a play. 30 seconds is the usual threshold for a stream to count; change it with `--min-seconds`.
- **Streams**: every record, whatever its length.
- **Top artists / albums / podcasts**: ranked by minutes. **Top songs**: ranked by plays (ties broken by minutes). `--json` also gives artists by plays and songs by minutes.
- **First played**: the first stream of that artist or song in the data (even a skip).
- **Year by year**: calendar years in your time zone. "New artists" counts artists whose first stream in the data falls in that year; the first year of the data shows every artist as new.
- **Days with listening, longest streak, biggest day**: calendar days in your time zone with any stream.
- **Heatmap and peak hour**: minutes by weekday and hour. Spotify's `ts` is when a stream ended, so a long podcast lands in the hour it finished.
- **Skip rate**: songs marked `skipped`, or ended with the next button before `--min-seconds`, out of songs that have skip information. Account data has none, so skip, shuffle and offline rates need the extended history.
- **On repeat**: most plays of one song in one day.
- **Devices and countries**: shares of streams by Spotify's `platform` (grouped into iPhone/iPad, Android, Mac, Windows, Web player, speakers, consoles, TV, car...) and `conn_country`.
- **Personality lines**: only printed when a threshold is met, with the number behind it: night owl (25%+ of minutes 10 pm to 4 am), early riser (20%+ 5 to 9 am), weekend listener (40%+ on Sat/Sun), superfan (one artist 15%+ of music time), explorer or loyal (plays per artist), skipper (40%+ skipped), podcast person (30%+ of time).
- **Private sessions**: included unless `--exclude-private`. Streams with no title (local files, removed tracks) count toward total minutes only.

## Why it differs from Spotify Wrapped

Wrapped covers roughly January 1 to early November, uses Spotify's own (unpublished) counting rules, and is built from Spotify's servers, not your download. These stats cover exactly the dates you pick, use the rules above, and include everything in the export. Expect the same top artists in most years, with different minute totals. Never present these numbers as Spotify's official Wrapped.
