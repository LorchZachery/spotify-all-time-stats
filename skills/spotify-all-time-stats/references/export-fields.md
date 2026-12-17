# Fields in the export and how they're read

## Extended Streaming History (`Streaming_History_*.json`, `endsong_*.json`)

A JSON list of streams. Fields read:

| Field | Meaning | Used as |
|---|---|---|
| `ts` | When the stream ended, UTC (`2023-04-05T18:21:09Z`) | Time (converted with `--tz`) |
| `ms_played` | Milliseconds played | Minutes, play threshold |
| `master_metadata_track_name`, `master_metadata_album_artist_name`, `master_metadata_album_album_name` | Song, artist, album | Songs |
| `episode_name`, `episode_show_name` | Podcast episode and show | Podcasts (Video file: video podcasts) |
| `audiobook_title`, `audiobook_chapter_title` | Audiobook and chapter (newer exports) | Audiobooks |
| `spotify_track_uri`, `spotify_episode_uri` | Spotify IDs | Kept internally |
| `platform` | Device/OS string | Device groups |
| `conn_country` | Country code | Countries |
| `reason_start`, `reason_end` | Why it started/ended (`trackdone`, `fwdbtn`, `clickrow`...) | Skips |
| `shuffle`, `skipped`, `offline`, `incognito_mode` | Flags | Rates, `--exclude-private` |

**Never read or output**: `ip_addr` / `ip_addr_decrypted`, `user_agent_decrypted`, `username`, `offline_timestamp`.

Records with no song, episode or audiobook name (local files, removed content) are kept as "unknown" and count only toward total minutes.

## Account data (`StreamingHistory_music_N.json`, `StreamingHistory_podcast_N.json`, `StreamingHistory0.json`)

| Field | Meaning |
|---|---|
| `endTime` | When the stream ended, UTC, to the minute (`2024-01-03 21:15`) |
| `artistName`, `trackName` | Music |
| `podcastName`, `episodeName` | Podcasts |
| `msPlayed` | Milliseconds played |

No album, skip, shuffle, device or country information, so those parts of the report are left out.

## Output files

- `export.py -o history.csv`: one row per stream with local date, time, weekday, artist or show, title, album, kind, seconds, counted_play (0/1), skipped, shuffle, offline, device group, country, reason_start, reason_end. UTF-8 with a byte-order mark for Excel.
- `export.py -o events.jsonl` (or `.json`): one event per stream: `{"source": "spotify", "kind": "listen", "at": local ISO time with offset, "title", "group" (artist or show), "seconds", "extra": {album, kind, platform, skipped, shuffle, offline, country}}`. This is the shared event shape used by Lorch Labs report tools.
