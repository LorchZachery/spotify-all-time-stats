#!/usr/bin/env python3
"""All-time (or per-year) listening stats from a Spotify data download, like Wrapped for any period.

Top artists, songs, albums, podcasts and audiobooks; total minutes; plays per year with each
year's top artist and song; new artists discovered each year; listening by hour and weekday;
longest daily streak; biggest day; most-repeated song in one day; skip, shuffle and offline rates.

Minutes count every second played (like Wrapped). Song "plays" count streams of at least
--min-seconds (default 30), the usual threshold for a stream to count.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spotifykit as sk  # noqa: E402

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sk.add_common_args(ap)
    ap.add_argument("--top", type=int, default=10, help="How many items in each top list (default 10)")
    args = ap.parse_args()
    plays, rep, tz = sk.load_filtered(args)
    s = sk.compute(plays, args.min_seconds * 1000, args.top, rep["first_seen"])
    s["source"] = rep["source"]
    s["time_zone"] = args.tz
    s["warnings"] = rep["warnings"]
    if args.json:
        rep.pop("first_seen", None)
        print(sk.dumps(s))
        return 0
    period = f"{args.year}" if args.year else f"{s['first'][:10]} to {s['last'][:10]}"
    o = [f"# Spotify stats, {period}\n",
         f"Times in {args.tz}. A song counts as a play after {args.min_seconds} s.\n",
         sk.md_table(["", ""], [
             ["Total listening", sk.fmt_minutes(s["total_ms"])],
             ["Music", sk.fmt_minutes(s["music_ms"])],
             ["Podcasts", sk.fmt_minutes(s["podcast_ms"])] if s["podcast_ms"] else ["Podcasts", "none"],
             ["Audiobooks", sk.fmt_minutes(s["audiobook_ms"])] if s["audiobook_ms"] else ["Audiobooks", "none"],
             ["Song plays", f"{s['plays']:,} (of {s['streams']:,} streams)"],
             ["Different songs / artists / albums", f"{s['unique_tracks']:,} / {s['unique_artists']:,} / " +
              (f"{s['unique_albums']:,}" if rep["source"] != "account" else "n/a (not in Account data)")],
             ["Days with listening", f"{s['days_listened']:,}" + (f" ({s['share_of_days']}% of days)" if s.get("share_of_days") else "")],
             ["Longest streak", f"{s['longest_streak']['days']} days" + (f" ({s['longest_streak']['from']} to {s['longest_streak']['to']})" if s['longest_streak']['days'] else "")],
             ["Biggest day", f"{s['biggest_day']['date']}, {s['biggest_day']['minutes']:,} min" if s.get("biggest_day") else "-"],
         ])]
    if s["top_artists"]:
        o.append("\n## Top artists (by minutes)\n")
        o.append(sk.md_table(["#", "Artist", "Minutes", "Plays", "First played"],
                             [[i, a["name"], f"{a['minutes']:,.0f}", f"{a['plays']:,}", a["first"]] for i, a in enumerate(s["top_artists"], 1)]))
    if s["top_tracks"]:
        o.append("\n## Top songs (by plays)\n")
        o.append(sk.md_table(["#", "Song", "Artist", "Plays", "Minutes"],
                             [[i, t["name"], t["by"], f"{t['plays']:,}", f"{t['minutes']:,.0f}"] for i, t in enumerate(s["top_tracks"], 1)]))
    if s["top_albums"]:
        o.append("\n## Top albums (by minutes)\n")
        o.append(sk.md_table(["#", "Album", "Artist", "Minutes"],
                             [[i, t["name"], t["by"], f"{t['minutes']:,.0f}"] for i, t in enumerate(s["top_albums"], 1)]))
    if s["top_shows"]:
        o.append("\n## Top podcasts (by minutes)\n")
        o.append(sk.md_table(["#", "Show", "Minutes", "First played"],
                             [[i, t["name"], f"{t['minutes']:,.0f}", t["first"]] for i, t in enumerate(s["top_shows"], 1)]))
    if s["top_audiobooks"]:
        o.append("\n## Audiobooks\n")
        o.append(sk.md_table(["#", "Book", "Minutes"], [[i, t["name"], f"{t['minutes']:,.0f}"] for i, t in enumerate(s["top_audiobooks"], 1)]))
    if len(s["years"]) > 1:
        o.append("\n## Year by year\n")
        o.append(sk.md_table(["Year", "Minutes", "Song plays", "Artists", "New artists", "Top artist", "Top song"],
                             [[y, f"{v['ms'] / 60000:,.0f}", f"{v['plays']:,}", f"{v['artists']:,}", f"{v['new_artists']:,}",
                               v["top_artist"], v["top_track"]] for y, v in s["years"].items()]))
    o.append("\n## When you listen\n")
    hrs = s["by_hour_minutes"]
    peak = max(range(24), key=lambda h: hrs[h])
    wk = s["by_weekday_minutes"]
    o.append(f"- Peak hour: {peak:02d}:00-{(peak + 1) % 24:02d}:00 ({hrs[peak]:,.0f} min).")
    o.append(f"- Top weekday: {WEEKDAYS[max(range(7), key=lambda d: wk[d])]}; quietest: {WEEKDAYS[min(range(7), key=lambda d: wk[d])]}.")
    if s.get("on_repeat"):
        r = s["on_repeat"]
        o.append(f"- On repeat: {r['track']} by {r['artist']}, {r['plays']} plays on {r['date']}.")
    if s.get("skip_rate") is not None:
        o.append(f"- Skipped {s['skip_rate']}% of songs; shuffle on for {s['shuffle_share']}%; offline for {s['offline_share']}%.")
    if s["platforms"]:
        o.append("- Devices: " + ", ".join(f"{p['name']} {p['percent']}%" for p in s["platforms"][:5]) + ".")
    if len(s["countries"]) > 1:
        o.append("- Countries: " + ", ".join(f"{p['name']} {p['percent']}%" for p in s["countries"][:6]) + ".")
    if s["personality"]:
        o.append("\n## Your listening personality\n")
        o += [f"- {x}" for x in s["personality"]]
    notes = list(s["warnings"])
    if s["incognito_streams"] and not args.exclude_private:
        notes.append(f"Includes {s['incognito_streams']:,} streams from private sessions (--exclude-private to leave them out).")
    if args.year or args.start or args.end:
        notes.append("'First played' is the first play in the whole history, not just this period.")
    if notes:
        o.append("\n## Notes\n")
        o += [f"- {w}" for w in notes]
    print("\n".join(o))
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):  # Windows pipes default to cp1252, which can't print emoji
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sk.run(main)
