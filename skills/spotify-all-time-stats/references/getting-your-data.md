# Getting your Spotify data

## Request it

1. Sign in at **spotify.com/account/privacy** (Account > Privacy settings) in a web browser.
2. Under **Download your data**, tick **Extended streaming history** (all-time plays). **Account data** (about one year of plays, plus playlists and library) is a separate box; ticking both is fine.
3. Choose **Request data**, then open the confirmation email Spotify sends and confirm.
4. Spotify emails a download link when the data is ready. Account data usually comes first; the extended history can take days to weeks (the privacy page shows Spotify's current estimate). The link expires after a while, so download and keep `my_spotify_data.zip`.

Menus change; if these steps don't match, search Spotify's support site for "Download your data".

## What's in the zip

| Folder / file | Covers | Used for |
|---|---|---|
| `Spotify Extended Streaming History/Streaming_History_Audio_YYYY-YYYY_N.json` | Every stream since the account was created: songs, podcasts, audiobooks | All-time stats (best) |
| `.../Streaming_History_Video_YYYY-YYYY.json` | Video podcasts | Included as podcasts |
| Older downloads: `MyData/endsong_N.json` | Same as the extended history (older file name) | Read the same way |
| `Spotify Account Data/StreamingHistory_music_N.json` (older: `StreamingHistory0.json`) | About the last year of songs | One-year stats when there's no extended history |
| `.../StreamingHistory_podcast_N.json` | About the last year of podcasts | Same |
| `Userdata.json`, `Playlist1.json`, `YourLibrary.json`, `SearchQueries.json`, `Inferences.json`... | Account, playlists, library, searches | Ignored |

You can pass the zip as is, the unzipped folder, or individual JSON files. If both the extended history and account data are given, the extended history is used and only account-data plays newer than it are added. Duplicates (the same file passed twice, or overlapping downloads) are removed and counted.

## Common problems

- **"No streaming history found"**: the zip has only account files (playlists, library). Request **Extended streaming history**.
- **Stats only cover one year**: that's the Account data. Request the extended history.
- **Recent weeks missing**: the export stops on the day Spotify built it. Request again later for newer plays.
- **Not valid JSON / cut off**: the download was interrupted. Download it again from the email link.
