"""Build the day's social assets from _tools/briefing.json.

Writes (repo root):
  social/YYYY-MM-DD/feed.png      1080x1350  Instagram/Facebook feed card ("Today in SI", 3 headlines)
  social/YYYY-MM-DD/story-N.png   1080x1920  Instagram stories, one headline each (N = 1..3)
  social/YYYY-MM-DD/wide.png      1600x900   landscape card (LinkedIn/X/og)
  social/latest.json              texts per platform + image URLs for this edition
  feed.xml                        RSS 2.0, newest first (editions list kept in _tools/editions.json)

Pure PIL + the bundled Archivo variable font, so it runs anywhere python3 + Pillow runs.
Usage: python3 social_render.py        (run after render.py; from any cwd)
"""
import json, os, re, html, datetime as dt
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
FONT = os.path.join(HERE, "fonts", "Archivo-VF.ttf")
BASE_URL = "https://welcome-to.si"

INK = (14, 20, 32)
PAPER = (242, 244, 247)
MUTED = (167, 175, 188)
YELLOW = (255, 212, 0)
CHIP_BG = (30, 37, 50)

brief = json.load(open(os.path.join(HERE, "briefing.json"), encoding="utf-8"))
DATE = brief["date"]
day = dt.date.fromisoformat(DATE)
DATE_LONG = day.strftime("%A, %-d %B %Y")
DATE_SHORT = day.strftime("%-d %b %Y")
items = brief["items"]


# ---------- fonts ----------
def font(size, weight=500, width=100):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([weight, width])  # axes: Weight, Width
    return f


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_lines(draw, text, max_w, max_lines, size, weight, width, min_size=28):
    """Shrink the font until the text fits in max_lines."""
    while size >= min_size:
        fnt = font(size, weight, width)
        lines = wrap(draw, text, fnt, max_w)
        if len(lines) <= max_lines:
            return fnt, lines
        size -= 2
    fnt = font(min_size, weight, width)
    lines = wrap(draw, text, fnt, max_w)[:max_lines]
    lines[-1] = lines[-1].rstrip(" ,;:") + "…"
    return fnt, lines


def draw_lines(draw, x, y, lines, fnt, fill, leading=1.08):
    h = fnt.size * leading
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += h
    return y


def stamp(draw, x, y, text, size=26):
    fnt = font(size, 700, 100)
    w = draw.textlength(text, font=fnt)
    pad_x, pad_y = 18, 9
    draw.rounded_rectangle((x, y, x + w + 2 * pad_x, y + size + 2 * pad_y), radius=10, fill=YELLOW)
    draw.text((x + pad_x, y + pad_y - 2), text, font=fnt, fill=INK)
    return y + size + 2 * pad_y


def chip(draw, x, y, text, size=24):
    fnt = font(size, 600, 100)
    w = draw.textlength(text, font=fnt)
    pad_x, pad_y = 14, 7
    draw.rounded_rectangle((x, y, x + w + 2 * pad_x, y + size + 2 * pad_y), radius=8, fill=CHIP_BG)
    draw.text((x + pad_x, y + pad_y - 2), text, font=fnt, fill=MUTED)
    return y + size + 2 * pad_y


def footer(draw, W, H, margin, size=30):
    fnt = font(size, 700, 100)
    draw.line((margin, H - margin - size - 36, W - margin, H - margin - size - 36), fill=PAPER, width=3)
    draw.text((margin, H - margin - size - 6), "welcome-to.si", font=fnt, fill=YELLOW)
    note = "Every line linked to its source"
    f2 = font(size - 6, 500, 100)
    draw.text((W - margin - draw.textlength(note, font=f2), H - margin - size - 2), note, font=f2, fill=MUTED)


def wordmark(draw, x, y, size=44):
    fnt = font(size, 800, 125)
    draw.text((x, y), "Welcome to SI", font=fnt, fill=PAPER)
    return y + size * 1.1


# ---------- cards ----------
def feed_card(path, W=1080, H=1350):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    m = 72
    y = m
    y = stamp(d, m, y, f"Today in SI · {DATE_SHORT}") + 26
    y = wordmark(d, m, y) + 30
    gap_budget = (H - m - 90) - y
    per = gap_budget / 3
    for it in items[:3]:
        top = y
        y = chip(d, m, y, it["lab"]) + 14
        fnt, lines = fit_lines(d, it["headline"], W - 2 * m, 3, 50, 700, 100, min_size=34)
        y = draw_lines(d, m, y, lines, fnt, PAPER, 1.1)
        y = top + per
        if it is not items[:3][-1]:
            d.line((m, y - 22, W - m, y - 22), fill=(45, 52, 66), width=2)
    footer(d, W, H, m)
    im.save(path, optimize=True)


def story_card(path, it, W=1080, H=1920):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    m = 84
    # keep clear of IG's top/bottom UI: content between 250 and 1670
    y = 260
    y = stamp(d, m, y, f"Today in SI · {DATE_SHORT}", size=28) + 40
    y = chip(d, m, y, it["lab"], size=28) + 28
    fnt, lines = fit_lines(d, it["headline"], W - 2 * m, 5, 78, 800, 100, min_size=52)
    y = draw_lines(d, m, y, lines, fnt, PAPER, 1.04) + 34
    d.line((m, y, m + 140, y), fill=YELLOW, width=6)
    y += 40
    body = it["body"]
    bf, blines = fit_lines(d, body, W - 2 * m, 9, 38, 500, 100, min_size=30)
    y = draw_lines(d, m, y, blines, bf, MUTED, 1.32)
    src = it["sources"][0]["label"] if it.get("sources") else ""
    if src:
        y += 36
        sf = font(28, 600, 100)
        d.text((m, y), "Source: " + src, font=sf, fill=PAPER)
    # footer inside the safe zone
    fnt = font(36, 700, 100)
    d.line((m, 1650, W - m, 1650), fill=PAPER, width=3)
    d.text((m, 1672), "welcome-to.si", font=fnt, fill=YELLOW)
    f2 = font(26, 500, 100)
    note = "Full briefing · link in bio"
    d.text((W - m - d.textlength(note, font=f2), 1680), note, font=f2, fill=MUTED)
    im.save(path, optimize=True)


def voices_list():
    v = brief.get("voices")
    if isinstance(v, dict):
        return v.get("items") or []
    return v or []


def pick_voice():
    """The quote for the card: the first voice short enough to read on a phone; else the shortest."""
    vs = voices_list()
    if not vs:
        return None
    ok = [v for v in vs if len(v.get("quote", "")) <= 220]
    return ok[0] if ok else min(vs, key=lambda v: len(v.get("quote", "")))


def voices_card(path, v, W=1080, H=1350):
    """Quote card for the feed: one verbatim quote, attribution, date."""
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    m = 72
    y = m
    y = stamp(d, m, y, f"Voices · {DATE_SHORT}") + 26
    y = wordmark(d, m, y) + 20
    top_free, bottom_free = y, H - m - 120   # area between the masthead and the footer rule
    q = v["quote"].strip()
    size = 80 if len(q) < 80 else 68 if len(q) < 140 else 56 if len(q) < 220 else 46
    fnt, lines = fit_lines(d, q, W - 2 * m, 10, size, 700, 100, min_size=36)
    sub = " · ".join(x for x in (v.get("role", ""), v.get("where", ""), dt.date.fromisoformat(v["date"]).strftime("%-d %B") if v.get("date") else "") if x)
    sf, slines = fit_lines(d, sub, W - 2 * m, 2, 30, 500, 100, min_size=24)
    n_more = max(len(voices_list()) - 1, 0)
    block = 150 + len(lines) * fnt.size * 1.18 + 40 + 34 + 52 + len(slines) * 30 * 1.25 + (70 if n_more else 0)
    y = max(top_free, top_free + (bottom_free - top_free - block) / 2)
    # big yellow opening quote mark
    qf = font(260, 800, 125)
    d.text((m - 10, y - 60), "“", font=qf, fill=YELLOW)
    y += 150
    y = draw_lines(d, m, y, lines, fnt, PAPER, 1.18) + 40
    d.line((m, y, m + 140, y), fill=YELLOW, width=6)
    y += 34
    who = font(40, 700, 100)
    d.text((m, y), v["who"], font=who, fill=PAPER)
    y += 52
    y = draw_lines(d, m, y, slines, sf, MUTED, 1.25)
    if n_more:
        y += 40
        mf = font(28, 600, 100)
        d.text((m, y), f"+ {n_more} more voices today on welcome-to.si", font=mf, fill=YELLOW)
    footer(d, W, H, m)
    im.save(path, optimize=True)


def evening_story(path, ev, W=1080, H=1920):
    """Story for the evening update: up to 3 new headlines."""
    its = ev.get("items") or []
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    m = 84
    y = 260
    y = stamp(d, m, y, f"Evening update · {DATE_SHORT}", size=28) + 30
    t = font(34, 500, 100)
    d.text((m, y), f"{len(its)} more from the labs since this morning", font=t, fill=MUTED)
    y += 70
    per = (1600 - y) / max(len(its[:3]), 1)
    for it in its[:3]:
        top = y
        y = chip(d, m, y, it["lab"], size=26) + 18
        fnt, lines = fit_lines(d, it["headline"], W - 2 * m, 4, 58, 800, 100, min_size=40)
        y = draw_lines(d, m, y, lines, fnt, PAPER, 1.06)
        y = top + per
        if it is not its[:3][-1]:
            d.line((m, y - 26, W - m, y - 26), fill=(45, 52, 66), width=2)
    fnt = font(36, 700, 100)
    d.line((m, 1650, W - m, 1650), fill=PAPER, width=3)
    d.text((m, 1672), "welcome-to.si", font=fnt, fill=YELLOW)
    f2 = font(26, 500, 100)
    note = "Full update · link in bio"
    d.text((W - m - d.textlength(note, font=f2), 1680), note, font=f2, fill=MUTED)
    im.save(path, optimize=True)


def wide_card(path, W=1600, H=900):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    m = 80
    y = m
    y = stamp(d, m, y, f"Today in SI · {DATE_SHORT}") + 24
    y = wordmark(d, m, y, 56) + 30
    per = ((H - m - 80) - y) / 3
    for it in items[:3]:
        top = y
        y = chip(d, m, y, it["lab"], 22) + 10
        fnt, lines = fit_lines(d, it["headline"], W - 2 * m, 2, 40, 700, 100, min_size=28)
        y = draw_lines(d, m, y, lines, fnt, PAPER, 1.1)
        y = top + per
    footer(d, W, H, m, 28)
    im.save(path, optimize=True)


# ---------- texts ----------
def bullets(n=6, sep="\n"):
    return sep.join(f"• {it['lab']}: {it['headline']}" for it in items[:n])


def texts():
    url = f"{BASE_URL}/editions/{DATE}/"
    num = brief.get("number") or {}
    num_line = f"Number of the day: {num['value']} – {num.get('label', '')}\n\n" if num.get("value") else ""
    fb = (f"Today in SI, {DATE_LONG}. What the labs said, read straight from the labs:\n\n"
          f"{bullets(6)}\n\n{num_line}"
          f"Every line linked to its source, plus the running scoreboard of who says SI and who still says AI: {url}")
    li = (f"Today in SI, {DATE_LONG}.\n\n"
          f"{bullets(6)}\n\n{num_line}"
          f"Six items a day, every line linked to the organisation that said it. Scoreboard of who actually says \"SI\": {url}")
    ig = (f"Today in SI, {DATE_LONG}.\n\n"
          f"{bullets(3)}\n\n"
          f"{('Number of the day: ' + num['value'] + ' – ' + num.get('label', '') + chr(10) + chr(10)) if num.get('value') else ''}"
          f"Three more on the page, every line linked to its source. Link in bio.\n\n"
          f"#superintelligence #SI #AI #technews #openai #anthropic #googledeepmind #nvidia #meta #mistral #welcometosi")
    # X: no URL (X charges per URL post); link lives in bio
    x = f"Today in SI, {DATE_SHORT}:\n\n"
    for it in items[:3]:
        line = f"• {it['headline']}\n"
        if len(x) + len(line) + 22 > 280:
            break
        x += line
    x += "\nAll six, sourced, in bio."
    out = {"facebook": fb, "linkedin": li, "instagram": ig, "x": x.strip()}

    v = pick_voice()
    if v:
        who = v["who"] + (f", {v['role']}" if v.get("role") else "")
        others = [w["who"] for w in voices_list() if w is not v][:6]
        more = (" Also today: " + ", ".join(others) + ".") if others else ""
        out["voices_facebook"] = (f"Voices, {DATE_LONG}. What the people who build and study this said today, in their own words:\n\n"
                                  f"“{v['quote']}”\n— {who}, {v.get('where', '')}\n\n{more}\n\nEvery quote verbatim and linked to the original: {url}#voices")
        out["voices_instagram"] = (f"“{v['quote']}”\n— {who}\n\n"
                                   f"Voices, {DATE_LONG}: {len(voices_list())} things said today by the people who build, study and cover this.{more} "
                                   f"Every quote verbatim and linked on the page. Link in bio.\n\n"
                                   f"#AI #superintelligence #SI #technews #bluesky #welcometosi")
    ev = brief.get("evening") or {}
    if ev.get("items"):
        out["evening"] = (f"Evening update, {DATE_LONG}: " + "; ".join(it["headline"] for it in ev["items"][:3]) + f". {url}#evening")
    return out


# ---------- RSS ----------
def rss(editions):
    def esc(s):
        return html.escape(s, quote=True)
    now = dt.datetime.now(dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">', '<channel>',
           '<title>Welcome to SI</title>', f'<link>{BASE_URL}/</link>',
           '<description>Daily briefing on superintelligence (SI), read straight from the labs.</description>',
           '<language>en</language>', f'<lastBuildDate>{now}</lastBuildDate>',
           f'<atom:link href="{BASE_URL}/feed.xml" rel="self" type="application/rss+xml"/>']
    for e in editions[:30]:
        pub = dt.datetime.fromisoformat(e["date"]).replace(hour=6, minute=30, tzinfo=dt.timezone.utc)
        out += ['<item>', f'<title>{esc(e["title"])}</title>', f'<link>{esc(e.get("url", BASE_URL + "/editions/" + e["date"] + "/"))}</link>',
                f'<guid isPermaLink="false">welcome-to-si-{e["date"]}</guid>',
                f'<pubDate>{pub.strftime("%a, %d %b %Y %H:%M:%S GMT")}</pubDate>',
                f'<description>{esc(e["description"])}</description>',
                f'<enclosure url="{esc(e["image"])}" type="image/png" length="0"/>', '</item>']
    out += ['</channel>', '</rss>', '']
    return "\n".join(out)


def main():
    out_dir = os.path.join(SITE, "social", DATE)
    os.makedirs(out_dir, exist_ok=True)
    feed_card(os.path.join(out_dir, "feed.png"))
    wide_card(os.path.join(out_dir, "wide.png"))
    for i, it in enumerate(items[:3], 1):
        story_card(os.path.join(out_dir, f"story-{i}.png"), it)
    t = texts()
    base = f"{BASE_URL}/social/{DATE}"
    latest = {"date": DATE, "texts": t,
              "images": {"feed": f"{base}/feed.png", "wide": f"{base}/wide.png",
                         "stories": [f"{base}/story-{i}.png" for i in range(1, min(3, len(items)) + 1)]}}
    v = pick_voice()
    if v:
        voices_card(os.path.join(out_dir, "voices.png"), v)
        latest["images"]["voices"] = f"{base}/voices.png"
    ev = brief.get("evening") or {}
    if ev.get("items"):
        evening_story(os.path.join(out_dir, "story-evening.png"), ev)
        latest["images"]["evening_story"] = f"{base}/story-evening.png"
    with open(os.path.join(SITE, "social", "latest.json"), "w", encoding="utf-8") as fh:
        json.dump(latest, fh, ensure_ascii=False, indent=1)
    # editions list (shared with render.py) – update today's entry, keep the rest
    ed_path = os.path.join(HERE, "editions.json")
    editions = json.load(open(ed_path, encoding="utf-8")) if os.path.exists(ed_path) else []
    entry = next((e for e in editions if e["date"] == DATE), None)
    if entry is None:
        entry = {"date": DATE}
        editions.append(entry)
    entry.update({"title": f"Today in SI, {DATE_LONG}", "description": t["linkedin"],
                  "image": latest["images"]["wide"], "url": f"{BASE_URL}/editions/{DATE}/"})
    entry.setdefault("summary", "; ".join(it["headline"] for it in items[:3]))
    editions.sort(key=lambda e: e["date"], reverse=True)
    with open(ed_path, "w", encoding="utf-8") as fh:
        json.dump(editions[:60], fh, ensure_ascii=False, indent=1)
    with open(os.path.join(SITE, "feed.xml"), "w", encoding="utf-8") as fh:
        fh.write(rss(editions))
    print("social assets:", out_dir, "| x:", len(t["x"]), "chars")


if __name__ == "__main__":
    main()
