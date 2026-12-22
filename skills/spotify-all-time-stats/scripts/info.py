#!/usr/bin/env python3
"""Check what's in a Spotify data download before making stats.

Lists the streaming history files found, which kind of export it is (Extended Streaming History,
covering the whole account, or Account data, covering about one year), the date range, how many
plays, songs, podcasts and audiobooks, and anything missing. Never prints IP addresses or user names.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spotifykit as sk  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", help="The Spotify .zip, the unzipped folder, or its .json files")
    ap.add_argument("--tz", default="UTC", help="Your time zone, for the dates and per-year counts (default UTC)")
    ap.add_argument("--json", action="store_true", help="JSON output")
    args = ap.parse_args()
    if not args.paths:
        import find_files
        return find_files.main(["--json"] if args.json else [])
    tz = sk.get_tz(args.tz)
    plays, rep = sk.load(args.paths)
    kinds = {}
    for p in plays:
        kinds.setdefault(p["kind"], [0, 0])
        kinds[p["kind"]][0] += 1
        kinds[p["kind"]][1] += p["ms"]
    years = {}
    for p in plays:
        y = p["ts"].astimezone(tz).year
        years.setdefault(y, [0, 0])
        years[y][0] += 1
        years[y][1] += p["ms"]
    first, last = plays[0]["ts"].astimezone(tz), plays[-1]["ts"].astimezone(tz)
    gaps = []
    ys = sorted(years)
    for a, b in zip(ys, ys[1:]):
        if b - a > 1:
            gaps.append(f"{a + 1}-{b - 1}" if b - a > 2 else str(a + 1))
    data = {"source": rep["source"], "files": rep["files"], "ignored_files": rep["ignored_files"],
            "first_play": first.isoformat(), "last_play": last.isoformat(), "time_zone": args.tz, "records": len(plays),
            "by_kind": {k: {"streams": v[0], "minutes": round(v[1] / 60000)} for k, v in kinds.items()},
            "per_year": {y: {"streams": v[0], "minutes": round(v[1] / 60000)} for y, v in years.items()}, "years_without_data": gaps, "warnings": rep["warnings"],
            "private_session_streams": sum(1 for p in plays if p["incognito"]),
            "countries": sorted({p["country"] for p in plays if p["country"]})}
    if args.json:
        print(sk.dumps(data))
        return 0
    label = {"extended": "Extended Streaming History (whole account, with album, skip and device details)",
             "account": "Account data (about the last year; songs, artists and minutes only)",
             "extended+account": "Extended Streaming History plus newer Account data"}[rep["source"]]
    out = [f"**Spotify export:** {label}\n",
           sk.md_table(["", ""], [["First play", first.strftime("%Y-%m-%d")], ["Last play", last.strftime("%Y-%m-%d")],
                                  ["Records", f"{len(plays):,}"]] +
                       [[{"track": "Songs", "episode": "Podcast episodes", "video": "Video podcasts",
                          "audiobook": "Audiobook chapters", "unknown": "Unknown (no title in the data)"}[k],
                         f"{v[0]:,} streams, {sk.fmt_minutes(v[1])}"] for k, v in sorted(kinds.items())]),
           "\n### Files read\n",
           sk.md_table(["File", "Type", "Records"], [[f["file"], f["type"], f"{f['records']:,}"] for f in rep["files"]])]
    out.append(f"\n### Per year ({args.tz})\n")
    out.append(sk.md_table(["Year", "Streams", "Minutes"], [[y, f"{v[0]:,}", f"{v[1] / 60000:,.0f}"] for y, v in sorted(years.items())]))
    notes = list(rep["warnings"])
    if gaps:
        notes.append("No plays at all in " + ", ".join(gaps) + " (account unused then, or missing files).")
    if data["private_session_streams"]:
        notes.append(f"{data['private_session_streams']:,} stream(s) were in private sessions. They're included "
                     "unless you add --exclude-private.")
    if kinds.get("unknown"):
        notes.append(f"{kinds['unknown'][0]:,} stream(s) have no title (local files, removed songs or ads); they count "
                     "toward total minutes only.")
    if args.tz.upper() == "UTC":
        notes.append("Times in the export are UTC. Pass --tz with your time zone (e.g. America/New_York) so days, "
                     "hours and years are right.")
    if rep["ignored_files"]:
        notes.append("Other files in the download (not listening history, ignored): " + ", ".join(rep["ignored_files"][:8]) +
                     (" ..." if len(rep["ignored_files"]) > 8 else ""))
    out.append("\n### Notes\n")
    out.append("\n".join(f"- {n}" for n in notes))
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):  # Windows pipes default to cp1252, which can't print emoji
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sk.run(main)
