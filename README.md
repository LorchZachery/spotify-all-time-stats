# Spotify All-Time Stats: Your Spotify Wrapped for All Time (or Any Year) from Your Data Download

An open-source **AI agent skill** that turns your Spotify data download into all-time listening stats. Ask your AI assistant "what are my most played songs of all time?", "make me a Wrapped for 2019", or "how many times have I listened to this song?" and it runs tested scripts on your real streaming history and gives you exact numbers, plus a shareable page and a story-size image.

Spotify Wrapped only covers one year and disappears. Your **Extended Streaming History** (your full Spotify listening history) has every stream since you opened your account, but it arrives as a pile of JSON files with hundreds of thousands of rows, far too many for a chatbot to read or add up. This skill does the counting with Python scripts and reports exactly what they found.

Works with **Claude Code, Claude.ai, ChatGPT, OpenAI Codex, Cursor, GitHub Copilot, Gemini CLI** and any agent that supports the open [Agent Skills](https://agentskills.io) format. The scripts are plain Python 3.9+ with no dependencies and work offline: your listening history never leaves your computer (or your AI tool's sandbox).

Not affiliated with or endorsed by Spotify.

**Guide and FAQ:** [lorchlabs.com/skills/spotify-all-time-stats](https://lorchlabs.com/skills/spotify-all-time-stats)

**Quick install** for Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI and other agents:

```bash
npx skills add LorchZachery/spotify-all-time-stats
```

The Claude Code plugin, Claude.ai and ChatGPT steps are under [Install](#install).

## Questions it answers

### Does Spotify have a listening history?
Yes. The app only shows recently played, but Spotify keeps every stream. Request your **Extended streaming history** (below) to get your whole Spotify listening history since you opened your account; this skill is the viewer and analyzer for it.

### How do I see my Spotify stats of all time?
Request your data from Spotify (below), give the `my_spotify_data.zip` to your assistant and ask. `stats.py` reports total minutes, song plays, your top artists, songs, albums, podcasts and audiobooks of all time, each year's number one artist and song, how many new artists you found each year, when you listen (hour and weekday), your longest daily streak, your biggest day, the song you played most in a single day, and your skip and shuffle rates.

### Can I get Spotify Wrapped for all time, or for a past year?
Spotify itself has no all-time Wrapped, and sites that sign in to your account only see about the last year. With your data download, yes: Spotify Wrapped all time stats, including your all-time top songs (`--top 100` for a longer list to copy into a playlist). `report.py` builds a Wrapped-style page for all time or any year (`--year 2017`), with your top lists, a year-by-year chart and a listening heatmap. A **Save image** button makes a 1080x1920 picture for Instagram or TikTok stories. The page is one HTML file that works offline.

### How many times have I listened to a song on Spotify?
`lookup.py --song "Song name"` gives plays, minutes, the first and last time you played it, plays per year and the most plays in one day. `--artist` adds your top songs by that artist and the artist's rank among everyone you listen to.

### How do I read my Spotify extended streaming history?
`info.py` checks the download, lists the files, the date range and what's in it, and `export.py` turns the whole history into one clean CSV with local times that opens in Excel or Google Sheets.

### How do I get my Spotify data?
Go to **spotify.com/account/privacy**, find **Download your data**, tick **Extended streaming history**, request it and confirm the email. Spotify emails a download link when it's ready; Spotify says the extended history can take up to 30 days. The one-year **Account data** arrives sooner and works too, but only covers about a year. Full steps: [references/getting-your-data.md](skills/spotify-all-time-stats/references/getting-your-data.md).

## Example output

`stats.py my_spotify_data.zip --tz America/Denver` (sample data):

```text
| Total listening                    | 7,004 min (117 h, 4.9 days)        |
| Song plays                         | 1,298 (of 1,594 streams)           |
| Longest streak                     | 59 days (2024-05-31 to 2024-07-28) |

## Year by year
| Year | Minutes | Song plays | Artists | New artists | Top artist  | Top song                   |
| 2021 | 1,874   | 332        | 6       | 6           | Aurora Lane | Slow Tide - Aurora Lane    |
| 2022 | 2,137   | 381        | 6       | 0           | Aurora Lane | Slow Tide - Aurora Lane    |

## Your listening personality
- Night owl: 26% of your listening is between 10 pm and 4 am.
- Superfan: 38% of your music time is Aurora Lane.
```

## Install

### Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI and other agents

```bash
npx skills add LorchZachery/spotify-all-time-stats
```

This uses the open-source [`skills`](https://github.com/vercel-labs/skills) installer (needs Node.js) and asks which agents to install for.

### Claude Code plugin

```text
/plugin marketplace add LorchZachery/spotify-all-time-stats
/plugin install spotify-all-time-stats@spotify-all-time-stats
```

### Claude.ai and the Claude desktop app

1. Download `spotify-all-time-stats.zip` from this repo's [Releases](https://github.com/LorchZachery/spotify-all-time-stats/releases) page.
2. In Claude, open **Customize > Skills** (on some plans and versions this is under **Settings**), choose **Add**, then **Upload skill**, and select the zip.
3. Turn the skill on. Skills need code execution enabled; on Team and Enterprise plans an admin may need to allow uploads.

### ChatGPT

1. Download `spotify-all-time-stats.zip` from [Releases](https://github.com/LorchZachery/spotify-all-time-stats/releases).
2. In ChatGPT, open **Skills** (at the time of writing: **Plugins** in the sidebar, then the **Skills** tab), choose **Add**, then **Upload from your computer**.
3. Skills in ChatGPT are currently available on Business, Enterprise, Healthcare and Edu workspaces, and a workspace admin may need to enable skill uploads. Menu names change; check OpenAI's help center if yours differ.

### Remote MCP server: ChatGPT, Claude and other apps, nothing to install

The same scripts also run as a free remote MCP server. No account, no sign-in:

```text
https://spotify-mcp.lorchlabs.com/mcp
```

- **ChatGPT**: open **Plugins**, choose **+**, then **Add custom MCP server**, paste the URL and pick **No authentication**.
- **Claude**: **Customize > Connectors > Add custom connector**, paste the URL, choose **No sign-in**.
- **Claude Code**: `claude mcp add --transport http spotify-all-time-stats https://spotify-mcp.lorchlabs.com/mcp`
- **Codex**: `codex mcp add spotify-all-time-stats --url https://spotify-mcp.lorchlabs.com/mcp`

Files are processed in memory and deleted when the tool finishes. Setup for VS Code, Cursor and other clients: [lorchlabs.com/mcp](https://lorchlabs.com/mcp).

### Manual install

Copy the `skills/spotify-all-time-stats` folder into your agent's skills folder (for example `~/.claude/skills/` for Claude Code).

## How to use it

Attach or point to your Spotify download and ask, for example:

- "Here's my Spotify data. What are my top 20 songs of all time?"
- "Make me a Spotify Wrapped for 2018 I can post."
- "How many times have I played Mr. Brightside, and when did I first play it?"
- "Which year did I listen the most, and who was my top artist each year?"
- "Put my whole listening history in a spreadsheet."

Tell it your time zone (or it will ask): Spotify records times in UTC.

## The scripts

All in `skills/spotify-all-time-stats/scripts/`, Python 3.9+ standard library only, each with `--help`, a markdown report by default and `--json`. They accept the `.zip` as downloaded, the unzipped folder, or the JSON files, and share `--tz`, `--year`, `--from`, `--to`, `--min-seconds` and `--exclude-private`.

| Script | What it does |
|---|---|
| `info.py` | What's in the download: export type, files, date range, songs/podcasts/audiobooks, gaps |
| `stats.py` | All-time or per-year stats: top lists, totals, year by year, time of day, streaks, skips, devices |
| `lookup.py` | One artist, song, album or podcast: plays, minutes, first and last play, per year |
| `report.py` | Shareable Wrapped-style HTML page with a 1080x1920 story image button |
| `export.py` | The full history as a CSV for Excel or Google Sheets, or as JSON events |

Run the tests with `python3 -m pytest -q` from `tests/` (or `python3 -m unittest discover -s tests`). They build exports in Spotify's real file layouts (Extended Streaming History with audio, video and audiobook records, and Account data) and check every total against an independent count, time-zone day boundaries, duplicate downloads, that IP addresses and user names never appear in any output, and a 200,000-stream history.

## How the numbers are counted

Minutes count every second played. A song counts as a "play" after 30 seconds (change with `--min-seconds`). Top artists, albums and podcasts are ranked by minutes, top songs by plays. Results won't exactly match Spotify Wrapped, which covers about January to early November and uses Spotify's own rules. Details: [references/how-stats-are-counted.md](skills/spotify-all-time-stats/references/how-stats-are-counted.md).

## FAQ

**Is my data uploaded anywhere?**
No. The scripts make no network requests. Your download includes IP addresses and device details; the scripts never read the IP addresses or your user name, and no output contains them.

**I only got one year of data. Why?**
You have the **Account data** package. Request **Extended streaming history** on the same privacy page for your whole account.

**Can I share the page?**
The story image shows only totals and your top 5s. The HTML page shows more of your listening history, so share it only with people you'd show that to.

**Does it need my Spotify password or an API key?**
No. It only reads the files Spotify sends you.

**Does it work for podcasts and audiobooks?**
Yes. Podcasts (including video podcasts) and audiobooks are counted and ranked separately from music.

## License

[MIT](LICENSE)

More free skills from Lorch Labs: [VCF contacts converter (CSV to VCF, merge duplicate contacts)](https://github.com/LorchZachery/vcf-contacts-converter) · [GPX file fixer (merge, convert and reduce GPX)](https://github.com/LorchZachery/gpx-file-fixer) · [Printable topo map (GPX to PDF map)](https://github.com/LorchZachery/printable-topo-map) · [Backcountry trip planner (hiking time calculator)](https://github.com/LorchZachery/backcountry-trip-planner) · [App store age verification (Texas SB 2420, California AB 1043)](https://github.com/LorchZachery/app-store-age-verification) · [App business review (legal review and launch checklist)](https://github.com/LorchZachery/app-business-review) · [Android developer verification (package name and signing key)](https://github.com/LorchZachery/android-developer-verification)

<sub>Made by Lorch Labs LLC · [lorchlabs.com](https://lorchlabs.com) · [admin@lorchlabs.com](mailto:admin@lorchlabs.com)</sub>
