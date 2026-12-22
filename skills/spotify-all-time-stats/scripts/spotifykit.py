"""Read a Spotify data download (Extended Streaming History or the one-year Account data) and
compute listening stats. Python 3.9+ standard library only.

Every play becomes a plain dict (see Play below). IP addresses, user agents and user names in the
export are never read into memory, printed or written.
"""
import collections
import datetime as dt
import json
import os
import re
import sys
import zipfile

VERSION = "1.1.0"
UTC = dt.timezone.utc


class SpotifyError(Exception):
    """Bad input: shown to the user; the script exits with code 1."""


# --------------------------------------------------------------------------- time zones

def get_tz(name):
    """'UTC', 'America/Denver', '+02:00' or '-7'. Returns a tzinfo."""
    if not name or name.upper() in ("UTC", "Z", "GMT"):
        return UTC
    m = re.fullmatch(r"([+-])(\d{1,2})(?::?(\d{2}))?", name.strip())
    if m:
        sign = -1 if m.group(1) == "-" else 1
        return dt.timezone(sign * dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0)))
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        raise SpotifyError(f"Unknown time zone '{name}'. Use a name like America/New_York or Europe/London, "
                           "or a fixed offset like -05:00. (On Windows, named zones need `pip install tzdata`.)")


# --------------------------------------------------------------------------- loading

KNOWN_OTHER = ("Userdata", "Identity", "Playlist", "YourLibrary", "SearchQueries", "Follow", "Payments",
               "Inferences", "Marquee", "Read Me", "ReadMe", "Wrapped", "YourSoundCapsule", "Identifiers",
               "DuoNewFamily", "FamilyPlan", "Podcast_Interactivity", "Streaming_History_Video_Downloads")


def _iter_json_sources(paths):
    """Yield (display_name, loader) for every .json file in the given zips, folders or files."""
    for p in paths:
        if not os.path.exists(p):
            raise SpotifyError(f"Not found: {p}")
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    full = os.path.join(root, f)
                    if f.lower().endswith(".json"):
                        yield os.path.relpath(full, p), (lambda full=full: open(full, "rb").read())
                    elif f.lower().endswith(".zip"):
                        yield from _iter_zip(full)
        elif p.lower().endswith(".zip"):
            yield from _iter_zip(p)
        elif p.lower().endswith(".json"):
            yield os.path.basename(p), (lambda p=p: open(p, "rb").read())
        else:
            raise SpotifyError(f"{p}: expected the Spotify .zip, the unzipped folder, or its .json files.")


def _iter_zip(path):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise SpotifyError(f"{path} is not a valid zip file (download interrupted?). Download it again from the Spotify email.")
    for info in z.infolist():
        if info.filename.lower().endswith(".json") and not info.filename.startswith("__MACOSX"):
            yield os.path.basename(path) + "/" + info.filename, (lambda info=info: z.read(info))


def _kind_of(name, sample):
    base = os.path.basename(name)
    if not isinstance(sample, dict):
        return None
    if "ts" in sample and "ms_played" in sample:
        return "extended_video" if "video" in base.lower() else "extended"
    if "endTime" in sample and "msPlayed" in sample:
        if "podcastName" in sample:
            return "account_podcast"
        if "artistName" in sample:
            return "account_music"
        if "audiobookName" in sample or "audiobookTitle" in sample:
            return "account_audiobook"
        return "account_other"
    return None


def _clean(s):
    return s.strip() if isinstance(s, str) else ""


def _parse_ts(s):
    if not s:
        return None
    s = s.strip().replace("Z", "+00:00")
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        try:
            t = dt.datetime.strptime(s, "%Y-%m-%d %H:%M")
        except ValueError:
            return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=UTC)
    return t.astimezone(UTC)


def _from_extended(r, video):
    ts = _parse_ts(r.get("ts"))
    if ts is None:
        return None
    track, artist = _clean(r.get("master_metadata_track_name")), _clean(r.get("master_metadata_album_artist_name"))
    episode, show = _clean(r.get("episode_name")), _clean(r.get("episode_show_name"))
    book, chapter = _clean(r.get("audiobook_title")), _clean(r.get("audiobook_chapter_title"))
    if track:
        kind, title, group, album = "track", track, artist, _clean(r.get("master_metadata_album_album_name"))
        uri = r.get("spotify_track_uri") or ""
    elif episode or show:
        kind, title, group, album = ("video" if video else "episode"), episode, show, ""
        uri = r.get("spotify_episode_uri") or ""
    elif book or chapter:
        kind, title, group, album = "audiobook", chapter or book, book, ""
        uri = r.get("audiobook_chapter_uri") or r.get("audiobook_uri") or ""
    else:
        kind, title, group, album, uri = "unknown", "", "", "", ""
    skipped = r.get("skipped")
    return {
        "ts": ts, "ms": int(r.get("ms_played") or 0), "kind": kind, "title": title, "group": group,
        "album": album, "uri": uri or "", "platform": _platform(r.get("platform")),
        "country": _clean(r.get("conn_country")), "reason_start": _clean(r.get("reason_start")),
        "reason_end": _clean(r.get("reason_end")), "shuffle": bool(r.get("shuffle")),
        "skipped": bool(skipped) if skipped is not None else None, "offline": bool(r.get("offline")),
        "incognito": bool(r.get("incognito_mode")), "fmt": "extended",
    }


def _from_account(r, kind):
    ts = _parse_ts(r.get("endTime"))
    if ts is None:
        return None
    if kind == "account_music":
        k, title, group = "track", _clean(r.get("trackName")), _clean(r.get("artistName"))
    elif kind == "account_podcast":
        k, title, group = "episode", _clean(r.get("episodeName")), _clean(r.get("podcastName"))
    elif kind == "account_audiobook":
        k = "audiobook"
        group = _clean(r.get("audiobookName") or r.get("audiobookTitle"))
        title = _clean(r.get("chapterName") or r.get("chapterTitle")) or group
    else:
        k, title, group = "unknown", "", ""
    return {"ts": ts, "ms": int(r.get("msPlayed") or 0), "kind": k, "title": title, "group": group, "album": "",
            "uri": "", "platform": "", "country": "", "reason_start": "", "reason_end": "", "shuffle": None,
            "skipped": None, "offline": None, "incognito": None, "fmt": "account"}


PLATFORMS = (("web_player", "Web player"), ("web player", "Web player"), ("webplayer", "Web player"),
             ("watch", "Watch"), ("wear", "Watch"),
             ("android_tv", "TV"), ("android tv", "TV"), ("smart_tv", "TV"), ("tvos", "TV"), ("bravia", "TV"),
             ("tizen", "TV"), ("webos", "TV"), ("roku", "TV"), ("fire tv", "TV"), ("firetv", "TV"), ("_tv", "TV"),
             (" tv", "TV"), ("car", "Car"), ("auto", "Car"),
             ("cast", "Chromecast/speaker"), ("sonos", "Sonos"), ("playstation", "PlayStation"), ("ps4", "PlayStation"),
             ("ps5", "PlayStation"), ("xbox", "Xbox"), ("alexa", "Alexa"), ("echo", "Alexa"),
             ("ios", "iPhone/iPad"), ("iphone", "iPhone/iPad"), ("ipad", "iPhone/iPad"),
             ("android", "Android"), ("windows", "Windows"), ("os x", "Mac"), ("osx", "Mac"), ("macos", "Mac"),
             ("linux", "Linux"), ("amazon", "Amazon device"), ("google", "Google device"),
             ("partner", "Speaker/device"))


def _platform(p):
    p = (p or "").strip()
    if not p:
        return ""
    low = p.lower()
    for key, label in PLATFORMS:
        if key in low:
            return label
    return "Other"


def load(paths):
    """Load plays from Spotify exports. Returns (plays, report)."""
    files, plays_ext, plays_acc, skipped_files, bad = [], [], [], [], []
    for name, loader in _iter_json_sources(paths):
        base = os.path.basename(name)
        try:
            raw = loader()
            data = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError):
            bad.append(name)
            continue
        if not isinstance(data, list) or not data:
            skipped_files.append(base)
            continue
        kind = _kind_of(name, data[0])
        if kind is None:
            skipped_files.append(base)
            continue
        n = 0
        for r in data:
            if not isinstance(r, dict):
                continue
            if kind.startswith("extended"):
                p = _from_extended(r, kind == "extended_video")
                if p:
                    plays_ext.append(p)
                    n += 1
            else:
                p = _from_account(r, kind)
                if p:
                    plays_acc.append(p)
                    n += 1
        files.append({"file": name, "type": kind, "records": n})
    warnings = []
    if bad:
        warnings.append("Could not read (not valid JSON, maybe cut off): " + ", ".join(bad[:10]))
    if not plays_ext and not plays_acc:
        hint = ""
        if skipped_files:
            hint = (" It has other Spotify files (" + ", ".join(sorted(set(skipped_files))[:6]) +
                    ") but no listening history. Request 'Extended streaming history' on Spotify's Privacy page.")
        if bad:
            raise SpotifyError("No readable streaming history. These files are not valid JSON (cut off by an "
                               "interrupted download?): " + ", ".join(bad[:5]) + ". Download the zip again from Spotify's email.")
        raise SpotifyError("No streaming history found." + hint)
    used = "extended"
    plays = plays_ext
    if plays_ext and plays_acc:
        last_ext = max(p["ts"] for p in plays_ext)
        newer = [p for p in plays_acc if p["ts"] > last_ext + dt.timedelta(minutes=1)]
        plays = plays_ext + newer
        used = "extended+account"
        warnings.append(f"Found both Extended Streaming History and Account data. Used the extended history "
                        f"(more detail) and added {len(newer):,} newer plays from the account data.")
    elif plays_acc:
        plays = plays_acc
        used = "account"
        warnings.append("Only Account data found: it covers about the last year and has no album, skip or "
                        "device details. For all-time stats, request 'Extended streaming history' on Spotify's "
                        "Privacy page (it can take days to weeks; the page shows Spotify's current estimate).")
    # drop exact duplicates (same file included twice, overlapping downloads)
    seen, uniq, dups = set(), [], 0
    for p in plays:
        k = (p["ts"], p["ms"], p["title"], p["group"])
        if k in seen:
            dups += 1
            continue
        seen.add(k)
        uniq.append(p)
    if dups:
        warnings.append(f"Removed {dups:,} duplicate records (the same file twice, or overlapping downloads).")
    uniq.sort(key=lambda p: p["ts"])
    rep = {"files": files, "ignored_files": sorted(set(skipped_files)), "source": used, "warnings": warnings,
           "records": len(uniq)}
    return uniq, rep


# --------------------------------------------------------------------------- filtering

def filter_plays(plays, tz, year=None, start=None, end=None, kinds=None, include_incognito=True):
    out = []
    for p in plays:
        loc = p["ts"].astimezone(tz)
        if year and loc.year != year:
            continue
        if start and loc.date() < start:
            continue
        if end and loc.date() > end:
            continue
        if kinds and p["kind"] not in kinds:
            continue
        if not include_incognito and p["incognito"]:
            continue
        q = dict(p)
        q["local"] = loc
        out.append(q)
    return out


def parse_date(s):
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        raise SpotifyError(f"Dates look like 2024-01-31; got '{s}'.")


# --------------------------------------------------------------------------- stats

def minutes(ms):
    return ms / 60000.0


def fmt_minutes(ms):
    m = ms / 60000.0
    if m < 120:
        return f"{m:,.0f} min"
    h = m / 60
    if h < 48:
        return f"{m:,.0f} min ({h:,.1f} h)"
    return f"{m:,.0f} min ({h:,.0f} h, {h / 24:,.1f} days)"


def is_skip(p, min_ms):
    if p["skipped"]:
        return True
    if p["reason_end"] in ("fwdbtn",) and p["ms"] < min_ms:
        return True
    return False


def compute(plays, min_ms=30000, top=10, first_seen=None):
    """All the numbers the reports need, from filtered plays (each with a 'local' datetime)."""
    music = [p for p in plays if p["kind"] == "track"]
    pods = [p for p in plays if p["kind"] in ("episode", "video")]
    books = [p for p in plays if p["kind"] == "audiobook"]
    counted = [p for p in music if p["ms"] >= min_ms]
    s = {"min_seconds": min_ms // 1000}
    s["total_ms"] = sum(p["ms"] for p in plays)
    s["music_ms"] = sum(p["ms"] for p in music)
    s["podcast_ms"] = sum(p["ms"] for p in pods)
    s["audiobook_ms"] = sum(p["ms"] for p in books)
    s["streams"] = len(music)
    s["plays"] = len(counted)
    s["first"] = plays[0]["local"].isoformat() if plays else None
    s["last"] = plays[-1]["local"].isoformat() if plays else None
    s["unique_tracks"] = len({(p["title"], p["group"]) for p in music})
    s["unique_artists"] = len({p["group"] for p in music if p["group"]})
    s["unique_albums"] = len({(p["album"], p["group"]) for p in music if p["album"]})
    s["unique_shows"] = len({p["group"] for p in pods if p["group"]})

    def top_by(items, key, value):
        agg = collections.defaultdict(lambda: [0, 0, None, None])  # ms, plays, first, last
        for p in items:
            k = key(p)
            if not k or (isinstance(k, tuple) and not k[0]):
                continue
            a = agg[k]
            a[0] += p["ms"]
            a[1] += p["ms"] >= min_ms
            a[2] = a[2] or p["local"]
            a[3] = p["local"]
        rows = sorted(agg.items(), key=lambda kv: (-kv[1][value], -kv[1][1 - value], str(kv[0])))
        out = []
        for k, v in rows[:top]:
            first = v[2]
            if first_seen and k in first_seen and first_seen[k] < first:
                first = first_seen[k]
            out.append({"name": k if isinstance(k, str) else k[0], "by": None if isinstance(k, str) else k[1],
                        "ms": v[0], "minutes": round(minutes(v[0]), 2), "plays": v[1],
                        "first": first.date().isoformat(), "last": v[3].date().isoformat()})
        return out

    s["top_artists"] = top_by(music, lambda p: p["group"], 0)
    s["top_artists_by_plays"] = top_by(music, lambda p: p["group"], 1)
    s["top_tracks"] = top_by(music, lambda p: (p["title"], p["group"]), 1)
    s["top_tracks_by_minutes"] = top_by(music, lambda p: (p["title"], p["group"]), 0)
    s["top_albums"] = top_by(music, lambda p: (p["album"], p["group"]), 0)
    s["top_shows"] = top_by(pods, lambda p: p["group"], 0)
    s["top_audiobooks"] = top_by(books, lambda p: p["group"], 0)

    # by year
    years = collections.OrderedDict()
    first_year = {}
    for p in music:
        if p["group"] and p["group"] not in first_year:
            first_year[p["group"]] = p["local"].year
    if first_seen:
        for a in first_year:
            if a in first_seen:
                first_year[a] = min(first_year[a], first_seen[a].year)
    for y in sorted({p["local"].year for p in plays}):
        yp = [p for p in plays if p["local"].year == y]
        ym = [p for p in yp if p["kind"] == "track"]
        ta = top_by(ym, lambda p: p["group"], 0)
        tt = top_by(ym, lambda p: (p["title"], p["group"]), 1)
        years[y] = {"ms": sum(p["ms"] for p in yp), "music_ms": sum(p["ms"] for p in ym),
                    "plays": sum(1 for p in ym if p["ms"] >= min_ms),
                    "artists": len({p["group"] for p in ym if p["group"]}),
                    "new_artists": sum(1 for a, fy in first_year.items() if fy == y),
                    "top_artist": ta[0]["name"] if ta else "", "top_track": (tt[0]["name"] + " - " + (tt[0]["by"] or "")) if tt else "",
                    "days_listened": len({p["local"].date() for p in yp})}
    s["years"] = years

    # time patterns
    hours = [0] * 24
    weekdays = [0] * 7
    months = [0] * 12
    heat = [[0] * 24 for _ in range(7)]
    by_day = collections.Counter()
    for p in plays:
        loc = p["local"]
        hours[loc.hour] += p["ms"]
        weekdays[loc.weekday()] += p["ms"]
        months[loc.month - 1] += p["ms"]
        heat[loc.weekday()][loc.hour] += p["ms"]
        by_day[loc.date()] += p["ms"]
    s["by_hour_minutes"] = [round(minutes(x), 1) for x in hours]
    s["by_weekday_minutes"] = [round(minutes(x), 1) for x in weekdays]
    s["by_month_minutes"] = [round(minutes(x), 1) for x in months]
    s["heatmap_minutes"] = [[round(minutes(x), 1) for x in row] for row in heat]
    s["days_listened"] = len(by_day)
    if by_day:
        d, ms = max(by_day.items(), key=lambda kv: (kv[1], kv[0]))
        s["biggest_day"] = {"date": d.isoformat(), "ms": ms, "minutes": round(minutes(ms))}
        span = (max(by_day) - min(by_day)).days + 1
        s["share_of_days"] = round(100 * len(by_day) / span, 1)
    s["longest_streak"] = longest_streak(sorted(by_day))
    # skips, shuffle, offline
    with_skip_info = [p for p in music if p["skipped"] is not None or p["reason_end"]]
    s["skip_rate"] = round(100 * sum(1 for p in with_skip_info if is_skip(p, min_ms)) / len(with_skip_info), 1) \
        if with_skip_info else None
    shuf = [p for p in music if p["shuffle"] is not None]
    s["shuffle_share"] = round(100 * sum(1 for p in shuf if p["shuffle"]) / len(shuf), 1) if shuf else None
    off = [p for p in plays if p["offline"] is not None]
    s["offline_share"] = round(100 * sum(1 for p in off if p["offline"]) / len(off), 1) if off else None
    s["incognito_streams"] = sum(1 for p in plays if p["incognito"])
    # on repeat: most plays of one track in one day
    rep = collections.Counter((p["local"].date(), p["title"], p["group"]) for p in counted)
    if rep:
        (d, t, a), n = max(rep.items(), key=lambda kv: (kv[1], kv[0][0]))
        s["on_repeat"] = {"date": d.isoformat(), "track": t, "artist": a, "plays": n}
    # most skipped tracks (by skips, at least 5 streams)
    sk = collections.defaultdict(lambda: [0, 0])
    for p in with_skip_info:
        k = (p["title"], p["group"])
        sk[k][1] += 1
        sk[k][0] += is_skip(p, min_ms)
    most = sorted(((v[0], v[1], k) for k, v in sk.items() if v[1] >= 5 and v[0]), key=lambda x: (-x[0], -x[1]))
    s["most_skipped"] = [{"name": k[0], "by": k[1], "skips": a, "streams": b} for a, b, k in most[:5]]
    # platforms, countries
    s["platforms"] = _share(collections.Counter(p["platform"] for p in plays if p["platform"]), plays)
    s["countries"] = _share(collections.Counter(p["country"] for p in plays if p["country"]), plays)
    # loyalty: years an artist appears in your top 5
    s["personality"] = personality(s, plays)
    return s


def _share(counter, plays):
    total = sum(counter.values())
    return [{"name": k, "streams": v, "percent": round(100 * v / total, 1)} for k, v in counter.most_common(8)] if total else []


def longest_streak(days):
    best, cur, start, best_range = 0, 0, None, None
    prev = None
    for d in days:
        if prev is not None and (d - prev).days == 1:
            cur += 1
        else:
            cur, start = 1, d
        if cur > best:
            best, best_range = cur, (start, d)
        prev = d
    if not best:
        return {"days": 0}
    return {"days": best, "from": best_range[0].isoformat(), "to": best_range[1].isoformat()}


def personality(s, plays):
    """A few plain, checkable labels derived from the numbers (never guessed)."""
    out = []
    total = sum(s["by_hour_minutes"]) or 1
    night = sum(s["by_hour_minutes"][h] for h in (22, 23, 0, 1, 2, 3)) / total
    morning = sum(s["by_hour_minutes"][h] for h in (5, 6, 7, 8)) / total
    if night >= 0.25:
        out.append(f"Night owl: {night:.0%} of your listening is between 10 pm and 4 am.")
    if morning >= 0.2:
        out.append(f"Early riser: {morning:.0%} of your listening is between 5 and 9 am.")
    wk = s["by_weekday_minutes"]
    if sum(wk):
        weekend = (wk[5] + wk[6]) / sum(wk)
        if weekend >= 0.4:
            out.append(f"Weekend listener: {weekend:.0%} of your minutes are on Saturdays and Sundays.")
    if s["top_artists"] and s["music_ms"]:
        share = s["top_artists"][0]["ms"] / s["music_ms"]
        if share >= 0.15:
            out.append(f"Superfan: {share:.0%} of your music time is {s['top_artists'][0]['name']}.")
    if s["unique_artists"] and s["plays"]:
        per = s["plays"] / s["unique_artists"]
        if per <= 4 and s["unique_artists"] >= 200:
            out.append(f"Explorer: {s['unique_artists']:,} different artists, about {per:.1f} plays each.")
        elif per >= 40:
            out.append(f"Loyal: about {per:.0f} plays per artist; you stick with what you love.")
    if s.get("skip_rate") is not None and s["skip_rate"] >= 40:
        out.append(f"Skipper: you skipped {s['skip_rate']:.0f}% of songs.")
    if s["podcast_ms"] and s["total_ms"] and s["podcast_ms"] / s["total_ms"] >= 0.3:
        out.append(f"Podcast person: {s['podcast_ms'] / s['total_ms']:.0%} of your time is podcasts.")
    return out


# --------------------------------------------------------------------------- generic events

def to_events(plays, tz):
    """The shared 'Event' record used by Lorch Labs report skills."""
    for p in plays:
        loc = p["ts"].astimezone(tz)
        yield {"source": "spotify", "kind": "listen", "at": loc.isoformat(), "title": p["title"],
               "group": p["group"], "seconds": round(p["ms"] / 1000, 3),
               "extra": {k: p[k] for k in ("kind", "album", "platform", "skipped", "shuffle", "offline", "country")
                         if p.get(k) not in (None, "")}}


# --------------------------------------------------------------------------- output helpers

def md_table(head, rows):
    def esc(x):
        return str(x).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(esc(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def add_common_args(ap):
    ap.add_argument("paths", nargs="+", help="The Spotify .zip, the unzipped folder, or Streaming_History*.json files")
    ap.add_argument("--tz", default="UTC",
                    help="Your time zone for days and hours, e.g. America/Chicago or --tz=-06:00 (default UTC, "
                         "which is what Spotify's timestamps use)")
    ap.add_argument("--year", type=int, help="Only this calendar year")
    ap.add_argument("--from", dest="start", help="Start date, e.g. 2020-01-01")
    ap.add_argument("--to", dest="end", help="End date (inclusive)")
    ap.add_argument("--min-seconds", type=int, default=30,
                    help="A song counts as a play after this many seconds (default 30; minutes always count every second)")
    ap.add_argument("--exclude-private", action="store_true", help="Leave out plays from private sessions")
    ap.add_argument("--json", action="store_true", help="JSON output")


def load_filtered(args, kinds=None):
    tz = get_tz(args.tz)
    plays, rep = load(args.paths)
    start = parse_date(args.start) if args.start else None
    end = parse_date(args.end) if args.end else None
    fp = filter_plays(plays, tz, args.year, start, end, kinds, not args.exclude_private)
    if not fp:
        span = f"{plays[0]['ts'].astimezone(tz).date()} to {plays[-1]['ts'].astimezone(tz).date()}"
        raise SpotifyError(f"No plays in that period. The data covers {span}.")
    first_seen = {}
    for p in plays:
        loc = p["ts"].astimezone(tz)
        for k in (p["group"], (p["title"], p["group"]), (p["album"], p["group"])):
            if k and k not in first_seen:
                first_seen[k] = loc
    rep["first_seen"] = first_seen
    rep["data_first"] = plays[0]["ts"].astimezone(tz)
    rep["data_last"] = plays[-1]["ts"].astimezone(tz)
    return fp, rep, tz


def ensure_parent(path):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)


def run(main):
    try:
        sys.exit(main() or 0)
    except SpotifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def dumps(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, default=str)
