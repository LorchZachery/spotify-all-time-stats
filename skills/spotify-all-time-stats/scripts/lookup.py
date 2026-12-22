#!/usr/bin/env python3
"""Look up one artist, song, album or podcast in a Spotify data download.

How many times you played it, total minutes, when you first and last played it, plays per year,
and for an artist, your top songs by them. Matching ignores case; partial names work, and if
several match they are listed so you can pick.
"""
import argparse
import collections
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spotifykit as sk  # noqa: E402


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(ch for ch in s if not unicodedata.combining(ch)).casefold().strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sk.add_common_args(ap)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--artist")
    g.add_argument("--song", "--track", dest="song")
    g.add_argument("--album")
    g.add_argument("--show", help="Podcast or audiobook name")
    ap.add_argument("--by", help="With --song or --album: the artist, to tell same-named songs apart")
    args = ap.parse_args()
    plays, rep, tz = sk.load_filtered(args)
    min_ms = args.min_seconds * 1000
    if args.artist:
        field, q, pool = "group", args.artist, [p for p in plays if p["kind"] == "track"]
    elif args.song:
        field, q, pool = "title", args.song, [p for p in plays if p["kind"] == "track"]
    elif args.album:
        field, q, pool = "album", args.album, [p for p in plays if p["kind"] == "track"]
    else:
        field, q, pool = "group", args.show, [p for p in plays if p["kind"] in ("episode", "video", "audiobook")]
    if args.by:
        pool = [p for p in pool if norm(args.by) in norm(p["group"])]
    nq = norm(q)
    exact = [p for p in pool if norm(p[field]) == nq]
    hits = exact or [p for p in pool if nq in norm(p[field])]
    if not hits:
        raise sk.SpotifyError(f"Nothing matching '{q}' in this period.")
    keyf = (lambda p: p[field]) if field == "group" else (lambda p: (p[field], p["group"]))
    names = collections.Counter(keyf(p) for p in hits)
    if len(names) > 1 and (not exact or field != "group"):
        opts = [{"name": k if isinstance(k, str) else k[0], "by": None if isinstance(k, str) else k[1], "streams": n}
                for k, n in names.most_common(15)]
        if args.json:
            print(sk.dumps({"ambiguous": True, "matches": opts}))
        else:
            what = "different songs or artists" if exact else "names"
            print(f"'{q}' matches {len(names)} {what}. Pick one and add --by ARTIST (or be more specific):\n")
            print(sk.md_table(["Name", "By", "Streams"], [[o["name"], o["by"] or "", o["streams"]] for o in opts]))
        return 0
    counted = [p for p in hits if p["kind"] != "track" or p["ms"] >= min_ms]
    years = collections.OrderedDict()
    for p in hits:
        y = p["local"].year
        years.setdefault(y, [0, 0])
        years[y][0] += p["ms"] >= min_ms if p["kind"] == "track" else 1
        years[y][1] += p["ms"]
    total_music = sum(p["ms"] for p in plays if p["kind"] == "track") or 1
    rank = None
    if args.artist:
        agg = collections.Counter()
        for p in plays:
            if p["kind"] == "track" and p["group"]:
                agg[p["group"]] += p["ms"]
        order = [a for a, _ in agg.most_common()]
        nm = hits[0]["group"]
        rank = order.index(nm) + 1 if nm in order else None
    top_songs = []
    if field in ("group", "album"):
        c = collections.defaultdict(lambda: [0, 0])
        for p in hits:
            c[p["title"]][0] += p["ms"] >= min_ms if p["kind"] == "track" else 1
            c[p["title"]][1] += p["ms"]
        top_songs = [{"name": k, "plays": v[0], "minutes": round(v[1] / 60000, 2)}
                     for k, v in sorted(c.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:10]]
    by_day = collections.Counter(p["local"].date() for p in counted)
    best_day = max(by_day.items(), key=lambda kv: (kv[1], kv[0])) if by_day else None
    name = hits[0][field] if field == "group" else hits[0][field]
    data = {"query": q, "match": name, "by": sorted({p["group"] for p in hits}) if field != "group" else None,
            "plays": len(counted), "streams": len(hits), "minutes": round(sum(p["ms"] for p in hits) / 60000, 1),
            "share_of_music_percent": round(100 * sum(p["ms"] for p in hits) / total_music, 2) if hits[0]["kind"] == "track" else None,
            "artist_rank": rank, "first": hits[0]["local"].isoformat(), "last": hits[-1]["local"].isoformat(),
            "first_song": hits[0]["title"] if field == "group" else None,
            "per_year": {y: {"plays": v[0], "minutes": round(v[1] / 60000, 1)} for y, v in years.items()},
            "top_songs": top_songs,
            "most_in_one_day": {"date": best_day[0].isoformat(), "plays": best_day[1]} if best_day else None,
            "skips": sum(1 for p in hits if sk.is_skip(p, min_ms)), "time_zone": args.tz}
    if args.json:
        print(sk.dumps(data))
        return 0
    o = [f"# {name}" + (f" ({', '.join(data['by'])})" if data["by"] else "") + "\n"]
    rows = [["Plays", f"{data['plays']:,}" + (f" (of {data['streams']:,} streams)" if data["streams"] != data["plays"] else "")],
            ["Minutes", f"{data['minutes']:,.0f}"],
            ["First played", data["first"][:16].replace("T", " ") + (f" ({data['first_song']})" if data["first_song"] else "")],
            ["Last played", data["last"][:16].replace("T", " ")]]
    if rank:
        rows.append(["Rank among your artists", f"#{rank}"])
    if data["share_of_music_percent"] is not None:
        rows.append(["Share of your music time", f"{data['share_of_music_percent']}%"])
    if data["most_in_one_day"]:
        rows.append(["Most in one day", f"{data['most_in_one_day']['plays']} on {data['most_in_one_day']['date']}"])
    if data["skips"]:
        rows.append(["Skipped", f"{data['skips']:,} times"])
    o.append(sk.md_table(["", ""], rows))
    o.append("\n## Per year\n")
    o.append(sk.md_table(["Year", "Plays", "Minutes"], [[y, v["plays"], f"{v['minutes']:,.0f}"] for y, v in data["per_year"].items()]))
    if top_songs:
        o.append("\n## " + {"track": "Top songs", "audiobook": "Top chapters"}.get(hits[0]["kind"], "Top episodes") + "\n")
        o.append(sk.md_table(["#", "Title", "Plays", "Minutes"], [[i, t["name"], t["plays"], f"{t['minutes']:,.0f}"] for i, t in enumerate(top_songs, 1)]))
    print("\n".join(o))
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):  # Windows pipes default to cp1252, which can't print emoji
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sk.run(main)
