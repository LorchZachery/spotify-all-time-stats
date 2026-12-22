---
name: spotify-all-time-stats
description: Spotify all-time stats from your own Spotify data download, like Wrapped for any period. Reads the my_spotify_data.zip (Extended Streaming History or the one-year Account data) with tested scripts and reports top artists, top songs of all time, albums, podcasts and audiobooks, total minutes, plays per year with each year's number one, new artists per year, listening by hour and weekday, longest streak, biggest day, skip and shuffle rates, and how many times you played any song or artist. Makes a shareable HTML page with a story-size image, and exports the full history to CSV for Excel. Use when someone asks for Spotify all-time stats, Spotify Wrapped all time stats or for a past year, their Spotify listening history, my most played songs of all time, how many times have I listened to a song, how many minutes have I listened on Spotify, to analyze or view Spotify extended streaming history, what's in my Spotify data request, or has Streaming_History_Audio JSON files. Works offline; nothing is uploaded.
license: MIT
compatibility: Python 3.9+ standard library. Works offline. Named time zones on Windows need the tzdata package; fixed offsets like -05:00 always work.
metadata:
  author: Lorch Labs LLC
  version: "1.1.0"
---

# Spotify All-Time Stats

Turn a Spotify data download into all-time (or any-period) listening stats with deterministic scripts. Exports hold tens or hundreds of thousands of plays: **never read the JSON into the chat, add numbers up by hand, or estimate**. Run the scripts and report what they print.

Not affiliated with Spotify. This works on the user's own data download; it does not log in to Spotify or use its API.

## Ground rules (always)

- **Inspect first** with `info.py`: it says which export this is (Extended Streaming History covers the whole account; Account data covers about one year), the date range, and what's missing. If only Account data is there, say plainly that "all time" means "the last year" until they request the extended history.
- **Ask for the time zone** (or infer it from where the user lives and confirm). Spotify's timestamps are UTC; without `--tz`, late-evening plays land on the wrong day and hours are off. Pass it to every script.
- **Report the script's numbers exactly** and say how they're counted: minutes count every second played; a song "play" is a stream of at least 30 seconds (`--min-seconds`). These won't match Spotify Wrapped exactly: Wrapped uses Spotify's own rules and period (roughly January to early November). Say so if the user compares.
- **Privacy.** The export contains IP addresses, devices and countries; the scripts never read IP addresses or user names, and outputs never contain them. Remind the user that the HTML page shows their listening history before they share it; the story image shows only totals and top 5s.
- Don't paste the whole history into the chat. Summaries, top lists and lookups only.

## Getting the data (when the user doesn't have it yet)

Read `references/getting-your-data.md`. In short: spotify.com/account/privacy > Download your data > tick **Extended streaming history** > Request, then confirm the email. Spotify emails a link to `my_spotify_data.zip` when it's ready, which can take days to weeks. The download link expires, so save the zip.

## Running the scripts

Scripts live in `scripts/` next to this file and need only Python 3.9+. Every script takes the `.zip` itself, the unzipped folder, or the `.json` files, plus `--tz` and `--json`; `stats.py`, `lookup.py`, `report.py` and `export.py` also take `--year`, `--from`, `--to`, `--min-seconds` and `--exclude-private`. All have `--help`. Output folders are created if needed. Exit code 0 is success, 1 is bad input (the message says why). On Windows, use `py` (or `python`) if `python3` isn't found.

**The user didn't say where the file is?** Don't ask for a path. Run `info.py` with no file (or `find_files.py`, with a folder to look in another place): it lists the likely files in Downloads, Desktop and Documents, newest first, with the next command. Name the one you are about to use, so the user can say if it's the wrong one. It reads only file names and the names inside zips.

Negative offsets need `=`: `--tz=-05:00`. Named zones (`--tz America/New_York`) are better because they handle daylight saving time.

| The user says | Run |
|---|---|
| "What's in my Spotify data?", "is this the right file?" | `info.py my_spotify_data.zip` |
| "My Spotify stats of all time", "top songs/artists of all time", "how many minutes" | `stats.py ZIP --tz ZONE` |
| "My Wrapped for 2019", "what did I listen to most in 2021?" | `stats.py ZIP --tz ZONE --year 2019` |
| "Make me a Wrapped", "something I can share", "a page/image" | `report.py ZIP --tz ZONE -o my-spotify.html` (add `--year`) |
| "How many times have I listened to X?", "when did I first play X?" | `lookup.py ZIP --tz ZONE --song "X" --by "ARTIST"` (or `--artist`, `--album`, `--show`). If several songs share the title, it lists them instead of adding them up: ask which one, then rerun with `--by` |
| "Put it in a spreadsheet", "export my history to Excel" | `export.py ZIP --tz ZONE -o history.csv` |

No code execution available? Explain what the scripts would compute and point the user to the repository; don't estimate from a sample of the JSON.

## Workflow

1. `info.py` on what the user gave you. Note the export type, date range and warnings.
2. Confirm the time zone (one question) unless already known.
3. Run what they asked for. For a general "show me my stats", run `stats.py` and offer the shareable page (`report.py`).
4. Report in this shape:

```markdown
**Your Spotify, <period>** (times in <zone>)

- <total minutes, plays, artists in one line>
- Top artist: ... · Top song: ... (<plays> plays)
- <2-4 highlights the script printed: streak, biggest day, year-by-year change, personality line>

<the top 5 artists and top 5 songs as short tables>

<any warning from the script, in plain words>
```

5. If you made the HTML page, give the path and say: open it in a browser; "Save image" makes a 1080x1920 PNG. With only Account data the page is titled "last year", not "all time".
6. "Which year did I listen the most?": answer from `stats.py`'s year-by-year table (minutes, and song plays if they differ), not from `info.py`'s stream counts.

## References

- `references/getting-your-data.md`: how to request the download, which files matter, what each covers, how long it takes.
- `references/how-stats-are-counted.md`: definitions of every number, and why they differ from Wrapped.
- `references/export-fields.md`: the fields in each file and how the scripts read them (including what is never read).
