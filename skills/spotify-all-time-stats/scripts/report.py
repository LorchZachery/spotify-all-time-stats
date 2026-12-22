#!/usr/bin/env python3
"""Make a shareable, self-contained HTML page of your Spotify listening: all-time or one year.

Cards with total minutes, top artists, songs, albums and podcasts, a year-by-year chart,
an hour-by-weekday heatmap, your longest streak and biggest day, and a few personality lines.
One file, no internet needed to open it, nothing sent anywhere. A "Save image" button in the
page makes a 1080x1920 PNG summary for stories.

The page is built from a plain list of cards (see render_html), so other data sources can reuse it.
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spotifykit as sk  # noqa: E402

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def e(x):
    return html.escape(str(x), quote=True)


# --------------------------------------------------------------------------- generic renderer

CSS = """
:root{--bg:#14121f;--card:#1f1c30;--ink:#f4f1ea;--muted:#b9b3cc;--a1:#ff7a59;--a2:#ffd166;--a3:#7bdff2;--a4:#b28dff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{padding:48px 24px 24px;max-width:1100px;margin:auto}h1{font-size:clamp(32px,6vw,60px);line-height:1.05;margin:0 0 8px}
header p{color:var(--muted);margin:0}.grid{display:grid;align-items:start;grid-auto-flow:dense;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px;padding:0 24px 48px;max-width:1100px;margin:auto}
.card{background:var(--card);border-radius:22px;padding:22px 22px 18px;overflow:hidden}.card h2{font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:0 0 12px}
.big{font-size:clamp(40px,7vw,64px);font-weight:800;line-height:1;color:var(--a2)}.note{color:var(--muted);margin-top:8px}
ol{margin:0;padding:0;list-style:none;counter-reset:i}ol li{counter-increment:i;display:flex;gap:12px;align-items:baseline;padding:6px 0;border-bottom:1px solid #ffffff10}
ol.plain li:before{content:none}ol li:before{content:counter(i);font-weight:800;color:var(--a1);min-width:1.4em}ol li span.n{flex:1;min-width:0}ol li small{color:var(--muted);display:block}
ol li b{white-space:nowrap;color:var(--a3);font-weight:600}.bars{display:flex;align-items:flex-end;gap:4px;height:150px;padding-top:8px}
.bars div{flex:1;background:linear-gradient(var(--a1),var(--a4));border-radius:6px 6px 2px 2px;min-height:2px;position:relative}
.labels{display:flex;gap:4px;margin-top:6px}.labels span{flex:1;text-align:center;font-size:11px;color:var(--muted);overflow:hidden;white-space:nowrap}
table.heat{table-layout:fixed;border-collapse:separate;border-spacing:2px;width:100%}table.heat td{height:16px;border-radius:3px;padding:0}table.heat th:first-child{width:34px}table.heat th{font-size:11px;color:var(--muted);font-weight:400;text-align:right;padding-right:4px}
.wide{grid-column:1/-1}.nums{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:18px}
.nums .lab{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:6px}.nums .big{font-size:clamp(34px,5vw,52px)}.text p{margin:6px 0}.foot{color:var(--muted);text-align:center;padding:0 24px 40px;font-size:13px}
button{background:var(--a2);color:#14121f;border:0;border-radius:999px;padding:12px 20px;font-weight:700;font-size:15px;cursor:pointer;margin-top:16px}
@media print{button{display:none}body{background:#fff;color:#000}.card{border:1px solid #ccc;background:#fff}}
"""

JS = r"""
function wrap(ctx,t,x,y,maxW,lh){const w=t.split(' ');let line='';for(const word of w){const test=line?line+' '+word:word;if(ctx.measureText(test).width>maxW&&line){ctx.fillText(line,x,y);line=word;y+=lh}else line=test}ctx.fillText(line,x,y);return y+lh}
function fit(ctx,t,maxW){if(ctx.measureText(t).width<=maxW)return t;while(t.length>1&&ctx.measureText(t+'…').width>maxW)t=t.slice(0,-1);return t+'…'}
function saveImage(){const s=JSON.parse(document.getElementById('share-data').textContent);const c=document.createElement('canvas');c.width=1080;c.height=1920;const x=c.getContext('2d');
const g=x.createLinearGradient(0,0,1080,1920);g.addColorStop(0,'#2a1f4f');g.addColorStop(1,'#14121f');x.fillStyle=g;x.fillRect(0,0,1080,1920);
const F='system-ui,-apple-system,Segoe UI,Roboto,sans-serif';x.fillStyle='#b9b3cc';x.font='600 40px '+F;x.fillText(s.kicker,80,150);
x.fillStyle='#f4f1ea';x.font='800 86px '+F;let y=wrap(x,s.title,80,260,920,96);x.fillStyle='#ffd166';x.font='800 150px '+F;x.fillText(s.big,80,y+130);
x.fillStyle='#b9b3cc';x.font='500 44px '+F;x.fillText(s.big_label,80,y+215);y+=320;
for(const l of s.lists){x.fillStyle='#b9b3cc';x.font='700 36px '+F;x.fillText(l.title.toUpperCase(),80,y);y+=66;
l.items.slice(0,5).forEach((it,i)=>{x.fillStyle='#ff7a59';x.font='800 50px '+F;x.fillText(String(i+1),80,y);x.fillStyle='#f4f1ea';x.font='600 48px '+F;x.fillText(fit(x,it,840),150,y);y+=70});y+=40}
if(s.line){x.fillStyle='#7bdff2';x.font='600 40px '+F;y=wrap(x,s.line,80,Math.min(y,1760),920,50)}
x.fillStyle='#b9b3cc';x.font='400 30px '+F;x.fillText(s.footer,80,1860);
const a=document.createElement('a');a.download=s.filename;a.href=c.toDataURL('image/png');a.click()}
"""


def render_html(doc):
    """doc = {"title", "subtitle", "cards": [...], "share": {...} or None, "footer"}.

    Card types: {"type": "big", "title", "value", "note"}, {"type": "numbers", "title", "items": [(label, value, note)]}, {"type": "list", "title", "items": [(name, sub, value)]},
    {"type": "bars", "title", "items": [(label, number)], "unit"}, {"type": "heatmap", "title", "rows": [...],
    "cols": [...], "values": [[...]]}, {"type": "text", "title", "lines": [...]}. Add "wide": True to span the row.
    """
    parts = []
    for c in doc["cards"]:
        cls = "card" + (" wide" if c.get("wide") else "") + (" text" if c["type"] == "text" else "")
        body = ""
        if c["type"] == "numbers":
            body = '<div class="nums">' + "".join(
                f'<div><div class="lab">{e(lab)}</div><div class="big">{e(val)}</div>' +
                (f'<div class="note">{e(note)}</div>' if note else "") + "</div>" for lab, val, note in c["items"]) + "</div>"
        elif c["type"] == "big":
            body = f'<div class="big">{e(c["value"])}</div>' + (f'<div class="note">{e(c["note"])}</div>' if c.get("note") else "")
        elif c["type"] == "list":
            lis = "".join(f'<li><span class="n">{e(n)}' + (f"<small>{e(sub)}</small>" if sub else "") + f'</span><b>{e(v)}</b></li>'
                          for n, sub, v in c["items"])
            body = f"<ol>{lis}</ol>" if c.get("numbered", True) else f'<ol class="plain">{lis}</ol>'
        elif c["type"] == "bars":
            mx = max([v for _, v in c["items"]] + [1e-9])
            bars = "".join(f'<div style="height:{max(1.5, 100 * v / mx):.1f}%" title="{e(lab)}: {v:,.0f} {e(c.get("unit", ""))}"></div>'
                           for lab, v in c["items"])
            labs = "".join(f"<span>{e(lab)}</span>" for lab, _ in c["items"])
            body = f'<div class="bars">{bars}</div><div class="labels">{labs}</div>'
        elif c["type"] == "heatmap":
            mx = max([v for row in c["values"] for v in row] + [1e-9])
            trs = []
            for rlab, row in zip(c["rows"], c["values"]):
                tds = "".join(f'<td style="background:rgba(255,122,89,{0.06 + 0.94 * (v / mx):.3f})" title="{e(rlab)} {e(cl)}: {v:,.0f} min"></td>'
                              for cl, v in zip(c["cols"], row))
                trs.append(f"<tr><th>{e(rlab)}</th>{tds}</tr>")
            foot = "".join(f'<th style="text-align:center">{e(cl) if i % 3 == 0 else ""}</th>' for i, cl in enumerate(c["cols"]))
            body = f'<table class="heat">{"".join(trs)}<tr><th></th>{foot}</tr></table>'
        elif c["type"] == "text":
            body = "".join(f"<p>{e(x)}</p>" for x in c["lines"])
        parts.append(f'<section class="{cls}"><h2>{e(c["title"])}</h2>{body}</section>')
    share = doc.get("share")
    button = ""
    script = ""
    if share:
        button = '<button onclick="saveImage()">Save image (1080x1920)</button>'
        data = json.dumps(share, ensure_ascii=False).replace("</", "<\\/")
        script = f'<script type="application/json" id="share-data">{data}</script><script>{JS}</script>'
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(doc["title"])}</title><style>{CSS}</style></head><body><header><h1>{e(doc["title"])}</h1>'
            f'<p>{e(doc.get("subtitle", ""))}</p>{button}</header><main class="grid">{"".join(parts)}</main>'
            f'<p class="foot">{e(doc.get("footer", ""))}</p>{script}</body></html>')


# --------------------------------------------------------------------------- Spotify cards

def num(n):
    return f"{n:,.0f}"


def build_doc(s, title, period, tz, show_since=True):
    nums = [("Minutes listened", num(s["total_ms"] / 60000),
             f"That's {s['total_ms'] / 3600000:,.0f} hours, or {s['total_ms'] / 86400000:,.1f} days."),
            ("Songs played", num(s["plays"]), f"{s['unique_tracks']:,} different songs by {s['unique_artists']:,} artists.")]
    if s["longest_streak"]["days"]:
        ls = s["longest_streak"]
        nums.append(("Longest streak", f"{ls['days']} days", f"{ls['from']} to {ls['to']}" +
                     (f". You listened on {s['share_of_days']}% of days." if s.get("share_of_days") else "")))
    if s.get("biggest_day"):
        nums.append(("Biggest day", f"{s['biggest_day']['minutes']:,} min", s["biggest_day"]["date"]))
    cards = [{"type": "numbers", "title": "The numbers", "wide": True, "items": nums}]
    if s["top_artists"]:
        cards.append({"type": "list", "title": "Top artists", "items": [
            (a["name"], f"since {a['first'][:4]}" if show_since else "", f"{a['minutes']:,.0f} min") for a in s["top_artists"][:10]]})
    if s["top_tracks"]:
        cards.append({"type": "list", "title": "Top songs", "items": [
            (t["name"], t["by"], f"{t['plays']:,} plays") for t in s["top_tracks"][:10]]})
    if s["top_albums"]:
        cards.append({"type": "list", "title": "Top albums", "items": [
            (t["name"], t["by"], f"{t['minutes']:,.0f} min") for t in s["top_albums"][:5]]})
    if s["top_shows"]:
        cards.append({"type": "list", "title": "Top podcasts", "items": [
            (t["name"], f"since {t['first'][:4]}" if show_since else "", f"{t['minutes']:,.0f} min") for t in s["top_shows"][:5]]})
    if s["top_audiobooks"]:
        cards.append({"type": "list", "title": "Audiobooks", "items": [
            (t["name"], "", f"{t['minutes']:,.0f} min") for t in s["top_audiobooks"][:5]]})
    if len(s["years"]) > 1:
        cards.append({"type": "bars", "title": "Minutes per year", "unit": "min", "wide": True,
                      "items": [(str(y), v["ms"] / 60000) for y, v in s["years"].items()]})
        cards.append({"type": "list", "title": "Your number one, year by year", "wide": True, "numbered": False, "items": [
            (str(y), f"Top song: {v['top_track']}" if v["top_track"] else "", v["top_artist"] or "-") for y, v in s["years"].items()]})
    else:
        cards.append({"type": "bars", "title": "Minutes per month", "unit": "min", "wide": True,
                      "items": list(zip(MONTHS, s["by_month_minutes"]))})
    cards.append({"type": "heatmap", "title": f"When you listen ({tz})", "wide": True, "rows": WEEKDAYS,
                  "cols": [f"{h:02d}" for h in range(24)], "values": s["heatmap_minutes"]})
    lines = list(s["personality"])
    if s.get("on_repeat"):
        r = s["on_repeat"]
        lines.append(f"On repeat: {r['track']} by {r['artist']}, {r['plays']} times on {r['date']}.")
    if s.get("skip_rate") is not None:
        lines.append(f"You skipped {s['skip_rate']:.0f}% of songs and had shuffle on {s['shuffle_share']:.0f}% of the time.")
    if s["platforms"]:
        lines.append("Mostly on " + ", ".join(f"{p['name']} ({p['percent']:.0f}%)" for p in s["platforms"][:3]) + ".")
    if lines:
        cards.append({"type": "text", "title": "Your listening personality", "lines": lines, "wide": True})
    lists = []
    if s["top_artists"]:
        lists.append({"title": "Top artists", "items": [a["name"] for a in s["top_artists"][:5]]})
    if s["top_tracks"]:
        lists.append({"title": "Top songs", "items": [t["name"] for t in s["top_tracks"][:5]]})
    share = {"kicker": period if period not in title else "From my Spotify data", "title": title, "big": num(s["total_ms"] / 60000), "big_label": "minutes listened",
             "lists": lists, "line": s["personality"][0] if s["personality"] else "",
             "footer": "Made from my Spotify data download", "filename": "spotify-stats.png"}
    return {"title": title, "subtitle": f"{period} · from your Spotify data download · times in {tz}",
            "cards": cards, "share": share,
            "footer": "Made locally from a Spotify data download with the free spotify-all-time-stats skill by Lorch Labs. "
                      "Not affiliated with Spotify."}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sk.add_common_args(ap)
    ap.add_argument("-o", "--output", help="HTML file to write (default: spotify-stats[-YEAR].html in the current folder)")
    ap.add_argument("--title", help="Page title (default: 'My Spotify, all time' or 'My Spotify YEAR')")
    args = ap.parse_args()
    plays, rep, tz = sk.load_filtered(args)
    s = sk.compute(plays, args.min_seconds * 1000, 10, rep["first_seen"])
    if args.year:
        period, title = str(args.year), args.title or f"My Spotify {args.year}"
    elif args.start or args.end or rep["source"] == "account":
        period = f"{s['first'][:10]} to {s['last'][:10]}"
        title = args.title or ("My Spotify, last year" if rep["source"] == "account" and not (args.start or args.end) else "My Spotify")
    else:
        period, title = f"{s['first'][:4]} to {s['last'][:4]}", args.title or "My Spotify, all time"
    doc = build_doc(s, title, period, args.tz, show_since=rep["source"] != "account")
    out = args.output or (f"spotify-stats-{args.year}.html" if args.year else "spotify-stats.html")
    for p in args.paths:
        if os.path.abspath(p) == os.path.abspath(out):
            raise sk.SpotifyError("Refusing to overwrite an input file.")
    sk.ensure_parent(out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render_html(doc))
    data = {"output": out, "period": period, "minutes": round(s["total_ms"] / 60000), "plays": s["plays"],
            "top_artist": s["top_artists"][0]["name"] if s["top_artists"] else None,
            "top_song": s["top_tracks"][0]["name"] if s["top_tracks"] else None,
            "cards": len(doc["cards"]), "time_zone": args.tz, "warnings": rep["warnings"]}
    if args.json:
        print(sk.dumps(data))
    else:
        print(f"**Done:** wrote `{out}` ({len(doc['cards'])} cards, {period}).\n")
        print(f"- {data['minutes']:,} minutes, {s['plays']:,} song plays; top artist {data['top_artist']}, top song {data['top_song']}.")
        print("- Open it in any browser. The 'Save image' button makes a 1080x1920 PNG for stories.")
        print("- It contains your listening history: share the image, or the page only with people you'd show that to.")
        for w in rep["warnings"]:
            print(f"- {w}")
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):  # Windows pipes default to cp1252, which can't print emoji
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sk.run(main)
