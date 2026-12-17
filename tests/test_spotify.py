import csv
import datetime as dt
import json
import os
import shutil
import tempfile
import unittest

from helpers import run, run_json
import fakedata
import spotifykit as sk


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.full = os.path.join(cls.tmp, "full")
        os.makedirs(cls.full)
        fakedata.write_extended(cls.full)
        fakedata.write_account(cls.full)
        cls.zip = fakedata.zip_folder(cls.full, os.path.join(cls.tmp, "my_spotify_data.zip"))
        cls.ext_only = os.path.join(cls.tmp, "ext")
        os.makedirs(cls.ext_only)
        fakedata.write_extended(cls.ext_only)
        cls.acc_only = os.path.join(cls.tmp, "acc")
        os.makedirs(cls.acc_only)
        fakedata.write_account(cls.acc_only)
        cls.records = fakedata.extended_records()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)


class Loading(Base):
    def test_zip_folder_and_files_give_same_plays(self):
        a, ra = sk.load([self.zip])
        b, rb = sk.load([self.full])
        self.assertEqual(len(a), len(b))
        self.assertEqual(ra["source"], "extended+account")
        files = [os.path.join(self.ext_only, "Spotify Extended Streaming History", f)
                 for f in os.listdir(os.path.join(self.ext_only, "Spotify Extended Streaming History")) if f.endswith(".json")]
        c, rc = sk.load(files)
        self.assertEqual(rc["source"], "extended")
        self.assertEqual(len(c), len(self.records) + 1)  # + one video record

    def test_kinds(self):
        plays, _ = sk.load([self.ext_only])
        kinds = {p["kind"] for p in plays}
        self.assertEqual(kinds, {"track", "episode", "video", "audiobook", "unknown"})
        book = [p for p in plays if p["kind"] == "audiobook"][0]
        self.assertEqual(book["group"], "The Long Walk Home")

    def test_account_only_warns(self):
        plays, rep = sk.load([self.acc_only])
        self.assertEqual(rep["source"], "account")
        self.assertTrue(any("about the last year" in w for w in rep["warnings"]))
        self.assertEqual(len(plays), 201)
        self.assertEqual(plays[0]["ts"].tzinfo, dt.timezone.utc)

    def test_duplicates_removed(self):
        plays, rep = sk.load([self.ext_only, self.ext_only])
        self.assertEqual(len(plays), len(self.records) + 1)
        self.assertTrue(any("duplicate" in w for w in rep["warnings"]))

    def test_no_history(self):
        d = os.path.join(self.tmp, "nohist")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "Userdata.json"), "w") as f:
            json.dump({"username": "x"}, f)
        with self.assertRaises(sk.SpotifyError) as cm:
            sk.load([d])
        self.assertIn("Extended streaming history", str(cm.exception))

    def test_bad_zip(self):
        p = os.path.join(self.tmp, "bad.zip")
        with open(p, "wb") as f:
            f.write(b"not a zip")
        with self.assertRaises(sk.SpotifyError):
            sk.load([p])

    def test_never_loads_ip_or_username(self):
        plays, _ = sk.load([self.full])
        blob = json.dumps(plays, default=str)
        self.assertNotIn(fakedata.IP, blob)
        self.assertNotIn(fakedata.USER, blob)


class Stats(Base):
    def test_numbers_match_independent_count(self):
        s = run_json("stats.py", self.ext_only, "--top", "50")
        recs = [r for r in self.records]
        music = [r for r in recs if r.get("master_metadata_track_name")]
        self.assertEqual(s["streams"], len(music))
        self.assertEqual(s["plays"], sum(1 for r in music if r["ms_played"] >= 30000))
        total = sum(r["ms_played"] for r in recs) + 600000  # + video record
        self.assertEqual(s["total_ms"], total)
        by_artist = {}
        for r in music:
            by_artist[r["master_metadata_album_artist_name"]] = by_artist.get(r["master_metadata_album_artist_name"], 0) + r["ms_played"]
        top = max(by_artist, key=by_artist.get)
        self.assertEqual(s["top_artists"][0]["name"], top)
        self.assertEqual(s["top_artists"][0]["ms"], by_artist[top])
        counts = {}
        for r in music:
            if r["ms_played"] >= 30000:
                k = r["master_metadata_track_name"]
                counts[k] = counts.get(k, 0) + 1
        self.assertEqual(s["top_tracks"][0]["plays"], max(counts.values()))

    def test_min_seconds_changes_plays_not_minutes(self):
        a = run_json("stats.py", self.ext_only)
        b = run_json("stats.py", self.ext_only, "--min-seconds", "1")
        self.assertGreater(b["plays"], a["plays"])
        self.assertEqual(a["total_ms"], b["total_ms"])

    def test_year_and_timezone(self):
        utc = run_json("stats.py", self.ext_only, "--year", "2022")
        den = run_json("stats.py", self.ext_only, "--year", "2022", "--tz", "America/Denver")
        self.assertTrue(utc["first"].startswith("2022-"))
        self.assertTrue(den["first"].endswith("-07:00") or den["first"].endswith("-06:00"))
        self.assertEqual(list(utc["years"]), ["2022"])
        # The 02:02 UTC record on 2022-02-02 is 19:02 on 2022-02-01 in Denver
        fixed = sk.filter_plays(sk.load([self.ext_only])[0], sk.get_tz("-07:00"))
        rec = [p for p in fixed if p["ts"] == dt.datetime(2022, 2, 2, 2, 2, 2, tzinfo=dt.timezone.utc)][0]
        self.assertEqual(rec["local"].date(), dt.date(2022, 2, 1))

    def test_streak(self):
        d = [dt.date(2024, 1, 1) + dt.timedelta(days=i) for i in (0, 1, 2, 5, 6, 7, 8, 20)]
        self.assertEqual(sk.longest_streak(d), {"days": 4, "from": "2024-01-06", "to": "2024-01-09"})
        self.assertEqual(sk.longest_streak([]), {"days": 0})

    def test_empty_period(self):
        p = run("stats.py", self.ext_only, "--year", "1999", check=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("The data covers", p.stderr)

    def test_bad_timezone(self):
        p = run("stats.py", self.ext_only, "--tz", "Mars/Olympus", check=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("Unknown time zone", p.stderr)

    def test_markdown_report(self):
        out = run("stats.py", self.zip, "--tz", "America/Denver").stdout
        self.assertIn("## Top artists", out)
        self.assertIn("## Year by year", out)
        self.assertNotIn(fakedata.IP, out)

    def test_account_only_has_no_skip_rate(self):
        s = run_json("stats.py", self.acc_only)
        self.assertIsNone(s["skip_rate"])
        self.assertEqual(s["top_albums"], [])


class Lookup(Base):
    def test_artist(self):
        d = run_json("lookup.py", self.ext_only, "--artist", "aurora lane")
        self.assertEqual(d["match"], "Aurora Lane")
        self.assertEqual(d["artist_rank"], 1)
        n = sum(1 for r in self.records if r.get("master_metadata_album_artist_name") == "Aurora Lane" and r["ms_played"] >= 30000)
        self.assertEqual(d["plays"], n)
        self.assertEqual(sum(v["plays"] for v in d["per_year"].values()), n)

    def test_song_accent_insensitive(self):
        d = run_json("lookup.py", self.ext_only, "--song", "cafe de noche")
        self.assertEqual(d["match"], "Café de Noche")

    def test_ambiguous(self):
        d = run_json("lookup.py", self.ext_only, "--song", "a")
        self.assertTrue(d["ambiguous"])

    def test_not_found(self):
        p = run("lookup.py", self.ext_only, "--artist", "Nobody", check=False)
        self.assertEqual(p.returncode, 1)


class Outputs(Base):
    def test_report_html(self):
        out = os.path.join(self.tmp, "r.html")
        d = run_json("report.py", self.zip, "--tz", "America/Denver", "-o", out)
        self.assertEqual(d["top_artist"], "Aurora Lane")
        with open(out, encoding="utf-8") as f:
            page = f.read()
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("Save image", page)
        self.assertIn("Aurora Lane", page)
        self.assertIn("Kofi &amp; the Tides", page)  # escaped
        self.assertNotIn(fakedata.IP, page)
        self.assertNotIn(fakedata.USER, page)
        self.assertNotIn("http://", page.replace("http://www.w3.org", ""))  # no external resources
        self.assertNotIn("https://", page)

    def test_report_escapes_script_breakout(self):
        from report import render_html
        page = render_html({"title": "</script><b>x", "cards": [{"type": "list", "title": "t", "items": [("<i>", "", "1")]}],
                            "share": {"title": "</script><script>alert(1)</script>", "kicker": "", "big": "1", "big_label": "",
                                      "lists": [], "line": "", "footer": "", "filename": "a.png"}})
        self.assertNotIn("<i>", page)
        self.assertEqual(page.count("</script>"), 2)

    def test_csv_export(self):
        out = os.path.join(self.tmp, "h.csv")
        d = run_json("export.py", self.ext_only, "--tz=-07:00", "-o", out)
        with open(out, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), d["rows"])
        self.assertEqual(len(rows), len(self.records) + 1)
        self.assertFalse(any(k.startswith("ip") for k in rows[0]))
        with open(out, encoding="utf-8-sig") as f:
            self.assertNotIn(fakedata.IP, f.read())

    def test_events_export(self):
        out = os.path.join(self.tmp, "e.jsonl")
        run("export.py", self.ext_only, "--music-only", "-o", out)
        with open(out, encoding="utf-8") as f:
            ev = [json.loads(x) for x in f]
        self.assertTrue(all(e["source"] == "spotify" and e["kind"] == "listen" for e in ev))
        self.assertTrue(all(e["extra"]["kind"] == "track" for e in ev))
        self.assertEqual(set(ev[0]), {"source", "kind", "at", "title", "group", "seconds", "extra"})

    def test_info(self):
        d = run_json("info.py", self.zip)
        self.assertEqual(d["source"], "extended+account")
        self.assertIn("Userdata.json", d["ignored_files"])
        self.assertNotIn(fakedata.IP, json.dumps(d))

    def test_help(self):
        for s in ("info.py", "stats.py", "lookup.py", "report.py", "export.py"):
            self.assertIn("usage", run(s, "--help").stdout)


class Regressions(Base):
    """Problems found by a fresh-agent test round."""
    def rec(self, ts, artist, track, ms=200000, platform="ios"):
        return {"ts": ts, "platform": platform, "ms_played": ms, "conn_country": "US", "ip_addr": fakedata.IP,
                "master_metadata_track_name": track, "master_metadata_album_artist_name": artist,
                "master_metadata_album_album_name": "A", "spotify_track_uri": "x", "episode_name": None,
                "episode_show_name": None, "spotify_episode_uri": None, "reason_start": "trackdone",
                "reason_end": "trackdone", "shuffle": False, "skipped": False, "offline": False,
                "offline_timestamp": None, "incognito_mode": False}

    def write(self, name, recs):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(recs, f)
        return p

    def test_same_title_different_artists_asks(self):
        p = self.write("Streaming_History_Audio_same.json", [
            self.rec("2020-01-01T10:00:00Z", "Band A", "Home"), self.rec("2020-01-02T10:00:00Z", "Band B", "Home"),
            self.rec("2020-01-03T10:00:00Z", "Band B", "Home")])
        d = run_json("lookup.py", p, "--song", "home")
        self.assertTrue(d["ambiguous"])
        d = run_json("lookup.py", p, "--song", "home", "--by", "band b")
        self.assertEqual(d["plays"], 2)

    def test_year_page_uses_first_ever_play(self):
        s = run_json("stats.py", self.ext_only, "--year", "2023")
        self.assertTrue(s["top_artists"][0]["first"].startswith("2021"))
        self.assertEqual(s["years"]["2023"]["new_artists"], 0)

    def test_account_page_not_called_all_time(self):
        out = os.path.join(self.tmp, "acc", "out", "a.html")  # folder doesn't exist yet
        run("report.py", self.acc_only, "-o", out)
        with open(out, encoding="utf-8") as f:
            page = f.read()
        self.assertNotIn("all time", page)
        self.assertNotIn("since 2024", page)

    def test_platforms(self):
        self.assertEqual(sk._platform("web_player osx ;chrome 120;desktop"), "Web player")
        self.assertEqual(sk._platform("Partner android_tv Sony;BRAVIA"), "TV")
        self.assertEqual(sk._platform("Partner ios_watch"), "Watch")
        self.assertEqual(sk._platform("iOS 17.1 (iPhone15,2)"), "iPhone/iPad")
        self.assertEqual(sk._platform("Android OS 13 API 33 (samsung, SM-G991U)"), "Android")
        self.assertEqual(sk._platform("OS X 10.15.7 [x86 8]"), "Mac")

    def test_info_takes_tz(self):
        d = run_json("info.py", self.ext_only, "--tz", "America/Denver")
        self.assertTrue(d["first_play"].endswith(("-07:00", "-06:00")))

    def test_truncated_file_message(self):
        p = os.path.join(self.tmp, "Streaming_History_Audio_cut.json")
        with open(p, "w") as f:
            f.write('[{"ts": "2020-01-01T00:00:00Z", "ms_played": 1')
        r = run("stats.py", p, check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not valid JSON", r.stderr)

    def test_export_creates_folder(self):
        out = os.path.join(self.tmp, "new", "dir", "h.csv")
        run("export.py", self.ext_only, "-o", out)
        self.assertTrue(os.path.exists(out))


class BigHistory(unittest.TestCase):
    def test_200k_streams(self):
        import time
        recs = fakedata.extended_records(n=200000, seed=1, days=4000)
        with tempfile.TemporaryDirectory() as d:
            fakedata.write_extended(d, recs)
            t = time.time()
            s = run_json("stats.py", d)
            self.assertEqual(s["streams"], sum(1 for r in recs if r.get("master_metadata_track_name")))
            self.assertLess(time.time() - t, 60)


if __name__ == "__main__":
    unittest.main()
