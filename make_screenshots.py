#!/usr/bin/env python3
"""Render the 3 board preview images (1400x900) from board.json with PIL.

Same layout, colours and data as dashboard/index.html. These are rendered
previews, not literal browser screenshots (no headless browser was
available in the build environment); retake from the dashboard in a real
browser before submission if the contest requires literal screenshots.
Views: 01 board (top rows), 02 detail (#9), 03 filtered (Derivatives).
"""
import json, pathlib, textwrap
from PIL import Image, ImageDraw, ImageFont

root = pathlib.Path(__file__).parent
B = json.loads((root / "board.json").read_text())
rows = B["rows"]
BG, CARD, LINE, TEXT, MUTED = "#0b1020", "#141b33", "#26315c", "#e8ecf8", "#9aa7c7"
GOLD, TEAL = "#ffd34d", "#5eead4"
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(size, bold=False): return ImageFont.truetype(FB if bold else F, size)
def money(n):
    return f"${n/1e9:.2f}B" if n >= 1e9 else f"${n/1e6:.1f}M" if n >= 1e6 else f"${round(n/1e3)}K"

def base(subtitle_lines):
    img = Image.new("RGB", (1400, 900), BG); d = ImageDraw.Draw(img)
    d.text((36, 26), "Token Launch Radar", font=font(34, True), fill=TEXT)
    badge = f"REAL DATA - DefiLlama {B['source']['snapshotDateUtc']}"
    bw = d.textlength(badge, font=font(13, True)) + 24
    d.rounded_rectangle([438, 34, 438 + bw, 62], 14, fill="#06351f", outline=TEAL)
    d.text((450, 40), badge, font=font(13, True), fill=TEAL)
    y = 76
    for line in subtitle_lines:
        d.text((36, y), line, font=font(15), fill=MUTED); y += 22
    cards = [("120 protocols", "Watchlist"),
             (money(sum(r["impliedFdvUsd"] for r in rows)), "Total implied FDV"),
             (rows[0]["protocol"], "Top pick"),
             (B["source"]["snapshotDateUtc"], "Snapshot (UTC)"),
             ("TVL x multiple", "Model")]
    x = 36
    for val, lab in cards:
        w = max(170, d.textlength(val, font=font(23, True)) + 36)
        d.rounded_rectangle([x, y + 8, x + w, y + 84], 14, fill=CARD, outline=LINE)
        d.text((x + 18, y + 20), val, font=font(23, True), fill=TEXT)
        d.text((x + 18, y + 54), lab, font=font(12), fill=MUTED)
        x += w + 14
    return img, d, y + 108

def controls(d, y, cat="All categories", chain="All chains"):
    x = 36
    for label, w in [("Search protocol", 210), (cat, 190), (chain, 170)]:
        d.rounded_rectangle([x, y, x + w, y + 40], 10, fill=CARD, outline=LINE)
        d.text((x + 12, y + 11), label, font=font(14), fill=MUTED if label.startswith(("Search", "All")) else TEXT)
        x += w + 10
    return y + 56

COLS = [(50, "#"), (110, "PROTOCOL"), (470, "CATEGORY"), (760, "PRIMARY CHAIN"),
        (950, "TVL"), (1060, "IMPLIED FDV"), (1230, "7D"), (1300, "SCORE")]
def table(d, y, view, limit):
    d.rectangle([36, y, 1364, y + 38], fill="#10172c")
    for x, h in COLS: d.text((x, y + 11), h, font=font(12, True), fill=MUTED)
    y += 38
    for r in view[:limit]:
        y += 6
        d.text((50, y), str(r["rank"]), font=font(15, True), fill=GOLD)
        d.text((110, y), r["protocol"][:34], font=font(15, True), fill=TEXT)
        d.text((470, y), r["category"][:30], font=font(14), fill=TEXT)
        d.text((760, y), r["chain"][:20], font=font(14), fill=TEXT)
        d.text((950, y), money(r["tvlUsd"]), font=font(14), fill=TEXT)
        d.text((1060, y), money(r["impliedFdvUsd"]), font=font(15, True), fill=TEAL)
        d.text((1230, y), "n/a" if r["change7dPct"] is None else f"{r['change7dPct']:.1f}%",
               font=font(14), fill=TEXT)
        d.text((1300, y), str(r["score"]), font=font(14), fill=TEXT)
        y += 30
        d.line([36, y, 1364, y], fill="#1e2950"); y += 6
    return y

SUB = ["Protocols with no token in the DefiLlama snapshot, wrapped/staked, bridge, CEX and chain TVL excluded,",
       f"ranked by implied launch value (TVL x category multiple). Source: {B['source']['endpoint']} fetched {B['source']['fetchedAtUtc']}.",
       "Token status is not independently verified - see board.json 'unverified'. Not investment advice."]

img, d, y = base(SUB); y = controls(d, y); table(d, y, rows, 13)
img.save(root / "screenshots/01-board.png")

r = rows[8]  # #9 Polymarket International
img, d, y = base(SUB); y = controls(d, y)
d.rounded_rectangle([36, y, 1364, y + 368], 14, fill=CARD, outline=LINE)
d.text((60, y + 18), f"#{r['rank']} {r['protocol']} - {money(r['impliedFdvUsd'])} implied FDV",
       font=font(26, True), fill=TEXT)
lines = [f"{r['category']} ({r['modelBucket']} x{r['multiple']}) on {r['chain']} | TVL {money(r['tvlUsd'])} | Score {r['score']} | slug {r['slug']}",
         f"{r['url']}", r["tokenStatus"]]
yy = y + 62
for line in lines:
    for w in textwrap.wrap(line, 118):
        d.text((60, yy), w, font=font(14), fill=MUTED); yy += 20
yy += 8
d.text((60, yy), "Genuine-use plan (compliant)", font=font(18, True), fill=TEXT); yy += 30
for i, step in enumerate(r["genuineUsePlan"], 1):
    for j, w in enumerate(textwrap.wrap(step, 112)):
        d.text((60, yy), (f"{i}. " if j == 0 else "    ") + w, font=font(14), fill="#c6cfe8"); yy += 20
table(d, y + 384, rows, 4)
img.save(root / "screenshots/02-detail.png")

view = [r for r in rows if r["category"] == "Derivatives"]
img, d, y = base(SUB); y = controls(d, y, cat="Derivatives"); table(d, y, view, 13)
img.save(root / "screenshots/03-filtered.png")
print("wrote 3 previews; filtered rows", len(view), "detail", r["protocol"])
