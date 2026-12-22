#!/usr/bin/env python3
"""Export a Spotify streaming history as one clean table (CSV for Excel or Google Sheets) or as
JSON events, with local times. IP addresses, user agents and user names are never included.

CSV columns: date, time (when the stream ended), utc_offset, weekday, artist_or_show, title, album, kind, seconds, counted_play,
skipped, shuffle, offline, platform, country, reason_start, reason_end.
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spotifykit as sk  # noqa: E402

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sk.add_common_args(ap)
    ap.add_argument("-o", "--output", required=True, help="Output file: .csv, or .json / .jsonl for events")
    ap.add_argument("--music-only", action="store_true", help="Only songs (no podcasts or audiobooks)")
    args = ap.parse_args()
    plays, rep, tz = sk.load_filtered(args, kinds={"track"} if args.music_only else None)
    out = args.output
    for p in args.paths:
        if os.path.abspath(p) == os.path.abspath(out):
            raise sk.SpotifyError("Refusing to overwrite an input file.")
    min_ms = args.min_seconds * 1000
    ext = os.path.splitext(out)[1].lower()
    if ext in (".csv", ".json", ".jsonl"):
        sk.ensure_parent(out)
    if ext == ".csv":
        with open(out, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["date", "time", "utc_offset", "weekday", "artist_or_show", "title", "album", "kind", "seconds", "counted_play",
                        "skipped", "shuffle", "offline", "platform", "country", "reason_start", "reason_end"])
            for p in plays:
                loc = p["local"]
                off = loc.strftime("%z")
                w.writerow([loc.date().isoformat(), loc.strftime("%H:%M:%S"), off[:3] + ":" + off[3:], WEEKDAYS[loc.weekday()], p["group"],
                            p["title"], p["album"], p["kind"], round(p["ms"] / 1000), int(p["kind"] == "track" and p["ms"] >= min_ms),
                            "" if p["skipped"] is None else int(p["skipped"]), "" if p["shuffle"] is None else int(p["shuffle"]),
                            "" if p["offline"] is None else int(p["offline"]), p["platform"], p["country"],
                            p["reason_start"], p["reason_end"]])
    elif ext in (".json", ".jsonl"):
        events = list(sk.to_events(plays, tz))
        with open(out, "w", encoding="utf-8") as f:
            if ext == ".jsonl":
                for e in events:
                    f.write(json.dumps(e, ensure_ascii=False) + "\n")
            else:
                json.dump(events, f, ensure_ascii=False, indent=1)
    else:
        raise sk.SpotifyError("Use -o with .csv, .json or .jsonl.")
    data = {"output": out, "rows": len(plays), "first": plays[0]["local"].isoformat(), "last": plays[-1]["local"].isoformat(),
            "time_zone": args.tz, "warnings": rep["warnings"]}
    if args.json:
        print(sk.dumps(data))
    else:
        print(f"**Done:** wrote {len(plays):,} rows ({data['first'][:10]} to {data['last'][:10]}, times in {args.tz}) to `{out}`.")
        if len(plays) > 1048575 and ext == ".csv":
            print("\n- More rows than Excel can show (1,048,576). Use --year, or open it in Google Sheets/another tool.")
        for w in rep["warnings"]:
            print(f"- {w}")
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):  # Windows pipes default to cp1252, which can't print emoji
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sk.run(main)
