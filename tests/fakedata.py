"""Deterministic fake Spotify exports in the real file layouts (field names as in Spotify's
Extended Streaming History and Account data downloads). IP addresses use the 203.0.113.0/24
documentation range and must never appear in any output."""
import datetime as dt
import json
import os
import random
import zipfile

ARTISTS = {
    "Aurora Lane": ["Northern Glass", "Paper Satellites", "Slow Tide", "Hollow Pines", "Lanterns"],
    "The Velvet Static": ["Neon Rain", "Cassette Hearts", "Static Bloom"],
    "Kofi & the Tides": ["Harbor Lights", "Saltwater", "Drift"],
    "Mira Solé": ["Café de Noche", "Árbol", "Luz"],
    "DJ Quartz": ["Prism", "Facet"],
    "Björn Ekdahl": ["Fjäll", "Midsommar"],
}
ALBUMS = {"Aurora Lane": "Glasshouse", "The Velvet Static": "Static Bloom", "Kofi & the Tides": "Harbor",
          "Mira Solé": "Noche", "DJ Quartz": "Facets", "Björn Ekdahl": "Nord"}
SHOWS = {"The Daily Curiosity": ["Why the sky is blue", "Octopus minds", "The first maps"],
         "Trail Talk": ["Packing light", "Desert miles"]}
IP = "203.0.113.77"
USER = "secret_username_123"


def extended_records(n=1500, seed=7, start=dt.datetime(2021, 3, 1, tzinfo=dt.timezone.utc), days=1100):
    rnd = random.Random(seed)
    weights = [40, 20, 15, 12, 8, 5]
    names = list(ARTISTS)
    out = []
    for i in range(n):
        t = start + dt.timedelta(days=rnd.randrange(days), hours=rnd.choice([7, 8, 12, 17, 18, 21, 22, 23]),
                                 minutes=rnd.randrange(60), seconds=rnd.randrange(60))
        if rnd.random() < 0.08:
            show = rnd.choice(list(SHOWS))
            out.append({"ts": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "platform": "ios", "ms_played": rnd.randrange(300000, 2400000),
                        "conn_country": "US", "ip_addr": IP, "master_metadata_track_name": None,
                        "master_metadata_album_artist_name": None, "master_metadata_album_album_name": None,
                        "spotify_track_uri": None, "episode_name": rnd.choice(SHOWS[show]), "episode_show_name": show,
                        "spotify_episode_uri": "spotify:episode:abc" + str(i), "audiobook_title": None,
                        "audiobook_uri": None, "audiobook_chapter_uri": None, "audiobook_chapter_title": None,
                        "reason_start": "clickrow", "reason_end": "endplay", "shuffle": False, "skipped": False,
                        "offline": False, "offline_timestamp": None, "incognito_mode": False})
            continue
        a = rnd.choices(names, weights)[0]
        song = rnd.choice(ARTISTS[a])
        skipped = rnd.random() < 0.2
        ms = rnd.randrange(2000, 25000) if skipped else rnd.randrange(150000, 260000)
        out.append({"ts": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "platform": rnd.choice(["iOS 17.2 (iPhone14,5)", "Android OS 14 API 34 (Google, Pixel 8)",
                                            "windows", "OS X 14.1.1 [arm 2]", "web_player linux;chrome"]),
                    "ms_played": ms, "conn_country": "US" if rnd.random() < 0.9 else "MX", "ip_addr": IP,
                    "user_agent_decrypted": None, "master_metadata_track_name": song,
                    "master_metadata_album_artist_name": a, "master_metadata_album_album_name": ALBUMS[a],
                    "spotify_track_uri": f"spotify:track:{abs(hash((a, song))) % 10**9}", "episode_name": None,
                    "episode_show_name": None, "spotify_episode_uri": None, "audiobook_title": None,
                    "audiobook_uri": None, "audiobook_chapter_uri": None, "audiobook_chapter_title": None,
                    "reason_start": rnd.choice(["trackdone", "clickrow", "fwdbtn"]),
                    "reason_end": "fwdbtn" if skipped else "trackdone", "shuffle": rnd.random() < 0.5,
                    "skipped": skipped, "offline": rnd.random() < 0.1, "offline_timestamp": None,
                    "incognito_mode": rnd.random() < 0.02})
    out.append({"ts": "2022-02-02T02:02:02Z", "username": USER, "platform": "Android OS", "ms_played": 120000,
                "conn_country": "US", "ip_addr_decrypted": IP, "master_metadata_track_name": None,
                "master_metadata_album_artist_name": None, "master_metadata_album_album_name": None,
                "spotify_track_uri": None, "episode_name": None, "episode_show_name": None,
                "spotify_episode_uri": None, "reason_start": "unknown", "reason_end": "unknown", "shuffle": False,
                "skipped": None, "offline": False, "offline_timestamp": 0, "incognito_mode": False})
    out.append({"ts": "2024-01-15T09:00:00Z", "platform": "ios", "ms_played": 1800000, "conn_country": "US",
                "ip_addr": IP, "master_metadata_track_name": None, "master_metadata_album_artist_name": None,
                "master_metadata_album_album_name": None, "spotify_track_uri": None, "episode_name": None,
                "episode_show_name": None, "spotify_episode_uri": None, "audiobook_title": "The Long Walk Home",
                "audiobook_uri": "spotify:show:book1", "audiobook_chapter_uri": "spotify:episode:ch1",
                "audiobook_chapter_title": "Chapter 1", "reason_start": "clickrow", "reason_end": "endplay",
                "shuffle": False, "skipped": False, "offline": False, "offline_timestamp": None, "incognito_mode": False})
    out.sort(key=lambda r: r["ts"])
    return out


def write_extended(folder, records=None):
    records = records if records is not None else extended_records()
    d = os.path.join(folder, "Spotify Extended Streaming History")
    os.makedirs(d, exist_ok=True)
    half = len(records) // 2
    with open(os.path.join(d, "Streaming_History_Audio_2021-2022_0.json"), "w", encoding="utf-8") as f:
        json.dump(records[:half], f)
    with open(os.path.join(d, "Streaming_History_Audio_2022-2024_1.json"), "w", encoding="utf-8") as f:
        json.dump(records[half:], f)
    video = [{"ts": "2023-05-05T20:00:00Z", "platform": "android", "ms_played": 600000, "conn_country": "US",
              "ip_addr": IP, "master_metadata_track_name": None, "master_metadata_album_artist_name": None,
              "master_metadata_album_album_name": None, "spotify_track_uri": None, "episode_name": "Video ep",
              "episode_show_name": "Trail Talk", "spotify_episode_uri": "spotify:episode:v1",
              "reason_start": "clickrow", "reason_end": "endplay", "shuffle": False, "skipped": False,
              "offline": False, "offline_timestamp": None, "incognito_mode": False}]
    with open(os.path.join(d, "Streaming_History_Video_2023.json"), "w", encoding="utf-8") as f:
        json.dump(video, f)
    with open(os.path.join(d, "ReadMeFirst_ExtendedStreamingHistory.pdf"), "wb") as f:
        f.write(b"%PDF-1.4\n")
    return d


def write_account(folder, start=dt.datetime(2024, 6, 1, tzinfo=dt.timezone.utc), n=200, seed=3):
    rnd = random.Random(seed)
    d = os.path.join(folder, "Spotify Account Data")
    os.makedirs(d, exist_ok=True)
    music, pods = [], []
    for i in range(n):
        t = start + dt.timedelta(hours=7 * i + rnd.randrange(5))
        a = rnd.choice(list(ARTISTS))
        music.append({"endTime": t.strftime("%Y-%m-%d %H:%M"), "artistName": a,
                      "trackName": rnd.choice(ARTISTS[a]), "msPlayed": rnd.randrange(1000, 240000)})
    pods.append({"endTime": "2024-07-01 08:00", "podcastName": "Trail Talk", "episodeName": "Packing light",
                 "msPlayed": 1500000})
    with open(os.path.join(d, "StreamingHistory_music_0.json"), "w", encoding="utf-8") as f:
        json.dump(music, f)
    with open(os.path.join(d, "StreamingHistory_podcast_0.json"), "w", encoding="utf-8") as f:
        json.dump(pods, f)
    with open(os.path.join(d, "Userdata.json"), "w", encoding="utf-8") as f:
        json.dump({"username": USER, "email": "someone@example.com", "creationTime": "2015-01-01"}, f)
    with open(os.path.join(d, "Playlist1.json"), "w", encoding="utf-8") as f:
        json.dump({"playlists": []}, f)
    return d


def zip_folder(folder, zpath):
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(folder):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, folder))
    return zpath
