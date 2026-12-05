"""Render welcome-to.si from news.json + briefing.json.

Lives in _tools/. Reads _tools/news.json + _tools/briefing.json and writes to the repo root:
  index.html                 today's edition (latest)
  editions/YYYY-MM-DD/index.html   permanent copy of each edition (archive)
  editions/index.html        archive listing
  about.html                 how the page is made
  news.json, robots.txt, sitemap.xml
It also maintains _tools/editions.json (one entry per edition; social_render.py adds the card image).
"""
import json, os, html, datetime as dt, shutil, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
BASE = "https://welcome-to.si"

# Set to the form action of your e-mail service (e.g. Buttondown embed URL) to enable the inline signup form.
SUBSCRIBE_FORM_ACTION = ""
SOCIAL = {
    "instagram": "https://www.instagram.com/welcome.to.si/",
    "facebook": "https://www.facebook.com/profile.php?id=61596821747337",
    "x": "https://x.com/welcometosi",
}

news = json.load(open(os.path.join(HERE, "news.json"), encoding="utf-8"))
brief = json.load(open(os.path.join(HERE, "briefing.json"), encoding="utf-8"))


def esc(s):
    return html.escape(str(s or ""), quote=True)


def nice_date(iso, long=False):
    if not iso:
        return ""
    d = dt.date.fromisoformat(iso[:10])
    return d.strftime("%A, %-d %B %Y") if long else d.strftime("%-d %b")


def nice_date_med(iso):
    return dt.date.fromisoformat(iso[:10]).strftime("%-d %B %Y")


gen = dt.datetime.strptime(news["generated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
try:
    from zoneinfo import ZoneInfo
    gen_txt = gen.astimezone(ZoneInfo("Europe/Ljubljana")).strftime("%-d %b %Y, %H:%M") + " CET"
except Exception:
    gen_txt = gen.strftime("%-d %b %Y, %H:%M UTC")

DATE = brief["date"]
edition_date = nice_date(DATE, long=True)
edition_url = f"{BASE}/editions/{DATE}/"
items = brief["items"]

# ---------------------------------------------------------------- CSS
CSS = """
:root {
  --paper: #ffffff; --paper-2: #f1f3f6; --ink: #0e1420; --ink-2: #596170; --line: #d9dde4;
  --si: #ffd400; --si-ink: #0e1420; --ok: #1f8f4e;
  --display: "Archivo", "Helvetica Neue", Arial, sans-serif; --body: "Archivo", "Helvetica Neue", Arial, sans-serif;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --paper: #0f131a; --paper-2: #181d26; --ink: #f2f4f7; --ink-2: #a7afbc; --line: #2b323e; color-scheme: dark; } }
:root[data-theme="dark"] { --paper: #0f131a; --paper-2: #181d26; --ink: #f2f4f7; --ink-2: #a7afbc; --line: #2b323e; color-scheme: dark; }
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; background: var(--paper); color: var(--ink); font-family: var(--body); font-size: 17px; line-height: 1.55; -webkit-font-smoothing: antialiased; }
.wrap { max-width: 1040px; margin: 0 auto; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
a { color: inherit; }
h1, h2, h3 { font-family: var(--display); margin: 0; line-height: 1.1; text-wrap: balance; }
h1 { font-stretch: 125%; font-weight: 800; font-size: clamp(2.4rem, 7vw, 4.6rem); line-height: 0.95; letter-spacing: -0.01em; }
h1 a { text-decoration: none; }
h2 { font-stretch: 125%; font-weight: 800; font-size: clamp(1.6rem, 3.6vw, 2.3rem); }
h3 { font-stretch: 100%; font-weight: 700; font-size: 1.3rem; line-height: 1.25; }
p { margin: 0; }
.muted { color: var(--ink-2); }
:focus-visible { outline: 3px solid var(--si); outline-offset: 2px; }

.mast { display: grid; gap: 18px; padding-block: 26px 26px; border-bottom: 3px solid var(--ink); }
.mast-top { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; flex-wrap: wrap; }
.mast nav { display: flex; gap: 20px; flex-wrap: wrap; font-weight: 500; font-size: 0.95rem; }
.mast nav a { text-decoration: none; }
.mast nav a:hover { text-decoration: underline; text-underline-offset: 4px; }
.dateline { display: flex; gap: 10px 28px; flex-wrap: wrap; align-items: center; color: var(--ink-2); font-size: 0.95rem; }
.dateline strong { color: var(--ink); font-weight: 600; }
.stamp { display: inline-block; background: var(--si); color: var(--si-ink); font-weight: 700; padding: 3px 10px; border-radius: 6px; font-size: 0.9rem; }
.standfirst { max-width: 58ch; font-size: 1.15rem; line-height: 1.45; text-wrap: pretty; }
.follow { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.follow span { color: var(--ink-2); font-size: 0.9rem; margin-right: 4px; }
.pill { display: inline-flex; align-items: center; gap: 6px; min-height: 36px; padding: 0 14px; border-radius: 999px; border: 1.5px solid var(--line); font-weight: 600; font-size: 0.9rem; text-decoration: none; }
.pill:hover { border-color: var(--ink); }
.pill.primary { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.pill.primary:hover { background: var(--si); color: var(--si-ink); border-color: var(--si); }

.edition-banner { background: var(--paper-2); border-bottom: 1px solid var(--line); font-size: 0.95rem; }
.edition-banner .wrap { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-block: 10px; }
.edition-banner a { font-weight: 600; }

.hero { display: grid; grid-template-columns: 1.1fr 1fr; gap: 28px; padding-block: 34px; border-bottom: 1px solid var(--line); }
.num { display: grid; gap: 8px; align-content: start; }
.num .kicker { font-size: 0.85rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-2); }
.num .value { font-family: var(--display); font-stretch: 125%; font-weight: 800; font-size: clamp(3rem, 9vw, 5.6rem); line-height: 0.95; letter-spacing: -0.02em; }
.num .label { max-width: 40ch; font-size: 1.05rem; text-wrap: pretty; }
.num .src { font-size: 0.9rem; }
.meter { display: grid; gap: 12px; align-content: start; padding: 22px; border-radius: 16px; background: var(--paper-2); }
.meter .kicker { font-size: 0.85rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-2); }
.meter .big { font-family: var(--display); font-stretch: 125%; font-weight: 800; font-size: clamp(1.6rem, 4vw, 2.4rem); line-height: 1.05; }
.meter .big b { color: var(--ok); }
.bar { display: flex; height: 14px; border-radius: 7px; overflow: hidden; background: var(--line); }
.bar i { display: block; height: 100%; background: var(--si); }
.meter .legend { display: flex; justify-content: space-between; gap: 12px; font-size: 0.9rem; color: var(--ink-2); flex-wrap: wrap; }
.meter .last { font-size: 0.95rem; }
.meter .last strong { font-weight: 700; }
.meter a.more { font-weight: 600; font-size: 0.9rem; }

section { padding-block: 48px; border-bottom: 1px solid var(--line); }
.sec-head { display: grid; gap: 10px; margin-bottom: 28px; }
.sec-head p { max-width: 62ch; text-wrap: pretty; }

.briefing { display: grid; gap: 34px; max-width: 72ch; }
.item { display: grid; gap: 10px; }
.item p { text-wrap: pretty; }
.chip { justify-self: start; display: inline-flex; align-items: center; height: 24px; padding: 0 9px; border-radius: 6px; background: var(--paper-2); font-size: 0.82rem; font-weight: 600; color: var(--ink-2); }
.src { font-size: 0.9rem; color: var(--ink-2); display: flex; flex-wrap: wrap; gap: 6px 18px; }
.src a { color: var(--ink); text-underline-offset: 3px; }

.evening { margin-top: 40px; padding-top: 28px; border-top: 2px dashed var(--line); display: grid; gap: 24px; max-width: 72ch; }
.evening-head { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
.evening-head .stamp { background: var(--ink); color: var(--paper); }
.evening-head span.t { color: var(--ink-2); font-size: 0.95rem; }

.voices { display: grid; grid-template-columns: 1fr 1fr; gap: 28px 36px; }
.voice { margin: 0; display: grid; gap: 10px; align-content: start; padding-left: 18px; border-left: 4px solid var(--si); }
.voice blockquote { margin: 0; }
.voice blockquote p { font-size: 1.12rem; font-weight: 600; line-height: 1.4; text-wrap: pretty; }
.voice figcaption { display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: baseline; font-size: 0.92rem; color: var(--ink-2); }
.voice figcaption strong { color: var(--ink); font-weight: 700; }
.voice figcaption a { color: var(--ink); font-weight: 600; text-decoration: none; }
.voice figcaption a:hover { text-decoration: underline; text-underline-offset: 3px; }
.voice .note { font-size: 0.95rem; color: var(--ink-2); text-wrap: pretty; }
.voice .kind { display: inline-block; padding: 0 7px; border-radius: 4px; background: var(--paper-2); font-size: 0.78rem; font-weight: 600; letter-spacing: 0.02em; text-transform: uppercase; }
#voices .src { margin-top: 28px; }

.share { display: grid; grid-template-columns: 220px 1fr; gap: 24px; align-items: center; }
.share img { width: 100%; height: auto; border-radius: 12px; border: 1px solid var(--line); display: block; }
.share .btns { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 14px; }
.share p { max-width: 56ch; }

.board { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.col { border-top: 3px solid var(--ink); padding-top: 14px; }
.col.yes { border-top-color: var(--si); }
.col h3 { font-size: 1.05rem; margin-bottom: 10px; }
.col ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
.col li { display: grid; gap: 2px; font-size: 0.95rem; }
.col li span { color: var(--ink-2); }
.timeline { margin-top: 28px; border-top: 1px solid var(--line); padding-top: 18px; }
.timeline h3 { font-size: 1.05rem; margin-bottom: 10px; }
.timeline ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.timeline li { display: grid; grid-template-columns: 6.5em minmax(0, 1fr); gap: 10px; font-size: 0.95rem; }
.timeline time { color: var(--ink-2); font-variant-numeric: tabular-nums; }
.timeline .to { display: inline-block; padding: 0 6px; border-radius: 4px; background: var(--si); color: var(--si-ink); font-weight: 700; font-size: 0.8rem; margin-right: 6px; }
#scoreboard .src { margin-top: 18px; }

.labs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 28px 32px; }
.lab { min-width: 0; display: grid; gap: 10px; align-content: start; }
.lab h3 { font-size: 1.05rem; padding-bottom: 8px; border-bottom: 2px solid var(--ink); }
.lab h3 a { text-decoration: none; }
.lab h3 a:hover { text-decoration: underline; text-underline-offset: 4px; }
.lab ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
.lab li { display: grid; grid-template-columns: 3.4em minmax(0, 1fr); gap: 8px; font-size: 0.95rem; line-height: 1.4; }
.lab time { color: var(--ink-2); font-variant-numeric: tabular-nums; white-space: nowrap; }
.lab a { text-decoration: none; }
.lab a:hover { text-decoration: underline; text-underline-offset: 3px; }

.subscribe { display: grid; grid-template-columns: 1.2fr 1fr; gap: 28px; align-items: center; }
.subscribe form { display: flex; gap: 8px; flex-wrap: wrap; }
.subscribe input[type=email] { flex: 1 1 220px; min-height: 44px; padding: 0 14px; border-radius: 8px; border: 1.5px solid var(--line); background: var(--paper); color: var(--ink); font: inherit; }
.btn { display: inline-flex; align-items: center; min-height: 44px; padding: 0 18px; border-radius: 8px; border: 2px solid var(--ink); font-weight: 600; text-decoration: none; background: transparent; color: inherit; font: inherit; cursor: pointer; }
.btn:hover { background: var(--ink); color: var(--paper); }
.btn.si { background: var(--si); border-color: var(--si); color: var(--si-ink); }
.btn.si:hover { background: var(--ink); border-color: var(--ink); color: var(--paper); }

.promo { display: flex; gap: 20px 32px; align-items: center; flex-wrap: wrap; }
.promo img { height: 32px; width: auto; }
.promo p { max-width: 56ch; }

.archive { list-style: none; margin: 0; padding: 0; display: grid; gap: 18px; max-width: 72ch; }
.archive li { display: grid; gap: 4px; padding-bottom: 18px; border-bottom: 1px solid var(--line); }
.archive a { font-weight: 700; text-decoration: none; font-size: 1.1rem; }
.archive a:hover { text-decoration: underline; text-underline-offset: 3px; }
.archive p { color: var(--ink-2); font-size: 0.95rem; }

.prose { max-width: 68ch; display: grid; gap: 16px; }
.prose h2 { font-size: 1.5rem; margin-top: 18px; }
.prose ul { margin: 0; padding-left: 1.2em; display: grid; gap: 6px; }

footer { padding-block: 32px 48px; display: grid; gap: 12px; color: var(--ink-2); font-size: 0.95rem; }
footer .addr { color: var(--ink); font-weight: 600; user-select: all; }
footer p { max-width: 70ch; text-wrap: pretty; }
footer nav { display: flex; gap: 18px; flex-wrap: wrap; }

@media (max-width: 860px) { .labs { grid-template-columns: 1fr 1fr; } .hero, .subscribe { grid-template-columns: 1fr; } }
@media (max-width: 860px) { .voices { gap: 24px; } }
@media (max-width: 560px) { .labs, .board, .share, .voices { grid-template-columns: 1fr; } section { padding-block: 36px; } .share { gap: 16px; } .share img { max-width: 260px; } }
"""

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='14' fill='%230e1420'/%3E"
           "%3Ctext x='32' y='43' text-anchor='middle' font-family='Arial Black,Arial,sans-serif' font-weight='900' font-size='30' fill='%23ffd400'%3ESI%3C/text%3E%3C/svg%3E")


def document(title, desc, canonical, body, og_image=f"{BASE}/og.png", og_type="website", extra_head=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<link rel="alternate" type="application/rss+xml" title="Welcome to SI" href="{BASE}/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Welcome to SI">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{FAVICON}">
<meta name="theme-color" content="#0e1420">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<style>{CSS}</style>{extra_head}
</head>
<body>
{body}
</body>
</html>
"""


def follow_pills():
    return f'''<div class="follow"><span>Follow</span>
      <a class="pill primary" href="#subscribe">Email</a>
      <a class="pill" href="/feed.xml">RSS</a>
      <a class="pill" href="{SOCIAL['instagram']}" rel="noopener">Instagram</a>
      <a class="pill" href="{SOCIAL['facebook']}" rel="noopener">Facebook</a>
    </div>'''


def masthead(nav_archive=True, home_link=False):
    h1 = '<a href="/">Welcome to SI</a>' if home_link else 'Welcome to SI'
    return f'''<header class="wrap mast">
  <div class="mast-top">
    <h1>{h1}</h1>
    <nav aria-label="Sections">
      <a href="/#today">Today</a>
      {'<a href="/#voices">Voices</a>' if voices_list() else ''}
      <a href="/#scoreboard">Who says SI</a>
      <a href="/#labs">From the labs</a>
      <a href="/editions/">Archive</a>
      <a href="/about.html">How it's made</a>
      <a href="https://made-with.si/" rel="noopener">The badge</a>
    </nav>
  </div>
  <p class="standfirst">What the labs said today, read straight from the labs. One page, updated daily, every line linked to the organisation that said it.</p>
  {follow_pills()}
</header>'''


def footer_html():
    return f'''<footer class="wrap">
  <nav><a href="/">Latest</a><a href="/editions/">Archive</a><a href="/about.html">How it's made</a><a href="/feed.xml">RSS</a><a href="{SOCIAL['instagram']}" rel="noopener">Instagram</a><a href="{SOCIAL['facebook']}" rel="noopener">Facebook</a><a href="{SOCIAL['x']}" rel="noopener">X</a></nav>
  <p>Welcome to SI is assembled each morning from primary sources only. Questions, corrections, sponsorship: <span class="addr">hello@made-with.si</span>.</p>
  <p>Part of the SI family: made-with.si, generated-by.si, designed-by.si, driven-by.si, expert-in.si. Infinit d.o.o., Ljubljana, Slovenia. © 2026.</p>
</footer>'''


# ---------------------------------------------------------------- page pieces
def hero_html():
    num = brief.get("number")
    sb = brief.get("scoreboard") or {}
    parts = []
    if num and num.get("value"):
        src = num.get("source") or {}
        src_html = f'<p class="src muted">Source: <a href="{esc(src.get("url"))}" rel="noopener">{esc(src.get("label"))}</a></p>' if src.get("url") else ""
        parts.append(f'''<div class="num">
      <span class="kicker">Number of the day</span>
      <div class="value">{esc(num["value"])}</div>
      <p class="label">{esc(num.get("label"))}</p>
      {src_html}
    </div>''')
    if sb:
        yes, no = len(sb.get("adopted", [])), len(sb.get("holding", []))
        total = max(yes + no, 1)
        pct = round(100 * yes / total)
        changes = sorted(sb.get("changes", []), key=lambda c: c["date"], reverse=True)
        last = changes[0] if changes else None
        last_html = (f'<p class="last">Latest switch: <strong>{esc(last["who"])}</strong>, {esc(nice_date_med(last["date"]))}</p>'
                     if last else "")
        parts.append(f'''<div class="meter">
      <span class="kicker">SI-o-meter · who says "SI"</span>
      <div class="big"><b>{yes}</b> switched · {no} still say AI</div>
      <div class="bar" role="img" aria-label="{pct}% of tracked organisations now say SI"><i style="width:{pct}%"></i></div>
      <div class="legend"><span>{pct}% of the organisations we track</span><span>as of {esc(nice_date(sb.get("as_of")))}</span></div>
      {last_html}
      <a class="more" href="#scoreboard">Full scoreboard and timeline →</a>
    </div>''')
    if not parts:
        return ""
    return '<div class="wrap hero">' + "\n".join(parts) + '</div>'


def briefing_html(lst=None):
    out = []
    for it in (items if lst is None else lst):
        srcs = " ".join(f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["label"])}</a>' for s in it["sources"])
        out.append(f'''
      <article class="item">
        <span class="chip">{esc(it["lab"])}</span>
        <h3>{esc(it["headline"])}</h3>
        <p>{esc(it["body"])}</p>
        <p class="src">{srcs}</p>
      </article>''')
    return "\n".join(out)


def evening_block():
    """Items added by the evening run (briefing.json["evening"] = {time, items}); empty when there was none."""
    ev = brief.get("evening") or {}
    ev_items = ev.get("items") or []
    if not ev_items:
        return ""
    when = f'Added {esc(ev.get("time"))} CET' if ev.get("time") else "Added this evening"
    return f'''
    <div class="evening" id="evening">
      <div class="evening-head"><span class="stamp">Evening update</span><span class="t">{when} · {len(ev_items)} more from the labs</span></div>
      <div class="briefing">{briefing_html(ev_items)}
      </div>
    </div>'''


def voices_list():
    v = brief.get("voices")
    if isinstance(v, dict):
        return v.get("items") or []
    return v or []


KIND_LABEL = {"post": "post", "essay": "essay", "paper": "paper", "thread": "discussion", "talk": "talk", "report": "report"}


def voices_html():
    vs = voices_list()
    if not vs:
        return ""
    intro = (brief.get("voices") or {}).get("intro") if isinstance(brief.get("voices"), dict) else None
    intro = intro or "What the people who build, study and cover this said today, in their own words. Quotes are verbatim and linked; our context is in grey."
    cards = []
    for v in vs:
        where = v.get("where", "")
        date = nice_date(v.get("date")) if v.get("date") else ""
        link_txt = " · ".join(x for x in (where, date) if x) or "source"
        role = f'<span>{esc(v["role"])}</span>' if v.get("role") else ""
        kind = f'<span class="kind">{esc(KIND_LABEL.get(v.get("kind", "post"), v.get("kind")))}</span>' if v.get("kind") else ""
        note = f'<p class="note">{esc(v["note"])}</p>' if v.get("note") else ""
        more = v.get("more") or {}
        more_html = f' <a href="{esc(more["url"])}" rel="noopener">{esc(more.get("label", "more"))} →</a>' if more.get("url") else ""
        cards.append(f'''
      <figure class="voice">
        <blockquote cite="{esc(v["url"])}"><p>“{esc(v["quote"])}”</p></blockquote>
        <figcaption><strong>{esc(v["who"])}</strong>{role}{kind}<a href="{esc(v["url"])}" rel="noopener">{esc(link_txt)} →</a>{more_html}</figcaption>
        {note}
      </figure>''')
    return f'''
  <section id="voices">
    <div class="sec-head">
      <h2>Voices</h2>
      <p class="muted">{esc(intro)}</p>
    </div>
    <div class="voices">{"".join(cards)}
    </div>
    <p class="src">Read every day: about 115 researchers, founders and reporters on Bluesky, 26 newsletters and blogs, the Hacker News front page and Hugging Face's daily papers. <a href="/about.html#voices">How the picks are made</a></p>
  </section>'''


def share_html():
    text = f"Today in SI, {nice_date_med(DATE)}: " + "; ".join(it["headline"] for it in items[:2]) + " — every line sourced."
    q = urllib.parse.quote
    x_url = f"https://twitter.com/intent/tweet?text={q(text)}&url={q(edition_url)}"
    li_url = f"https://www.linkedin.com/sharing/share-offsite/?url={q(edition_url)}"
    wa_url = f"https://wa.me/?text={q(text + ' ' + edition_url)}"
    return f'''
  <section id="share">
    <div class="share">
      <a href="/social/{DATE}/feed.png"><img src="/social/{DATE}/feed.png" alt="Today in SI card, {esc(nice_date_med(DATE))}" width="1080" height="1350" loading="lazy"></a>
      <div>
        <h2>Share today's briefing</h2>
        <p class="muted">Each edition has its own link and card. Pass it on; the card is free to reuse with a link back.</p>
        <div class="btns">
          <a class="btn si" href="{esc(x_url)}" rel="noopener">Post on X</a>
          <a class="btn" href="{esc(li_url)}" rel="noopener">LinkedIn</a>
          <a class="btn" href="{esc(wa_url)}" rel="noopener">WhatsApp</a>
          <button class="btn" type="button" data-copy="{esc(text + ' ' + edition_url)}">Copy text</button>
        </div>
      </div>
    </div>
  </section>'''


def scoreboard_html():
    sb = brief.get("scoreboard")
    if not sb:
        return ""

    def rows(lst):
        return "\n".join(f'<li><strong>{esc(r["who"])}</strong><span>{esc(r["note"])}</span></li>' for r in lst)
    srcs = " ".join(f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["label"])}</a>' for s in sb["sources"])
    changes = sorted(sb.get("changes", []), key=lambda c: c["date"], reverse=True)
    tl = ""
    if changes:
        lis = "\n".join(
            f'<li><time datetime="{esc(c["date"])}">{esc(nice_date(c["date"]))} {c["date"][:4]}</time><span><span class="to">→ {esc(c.get("to", "SI"))}</span><strong>{esc(c["who"])}</strong> · {esc(c.get("note"))}</span></li>'
            for c in changes)
        tl = f'<div class="timeline"><h3>Timeline of switches</h3><ol>{lis}</ol></div>'
    return f'''
  <section id="scoreboard">
    <div class="sec-head">
      <h2>Who is saying SI</h2>
      <p class="muted">{esc(sb["intro"])}</p>
    </div>
    <div class="board">
      <div class="col yes"><h3>Switched</h3><ul>{rows(sb["adopted"])}</ul></div>
      <div class="col no"><h3>Still AI</h3><ul>{rows(sb["holding"])}</ul></div>
    </div>
    {tl}
    <p class="src">As of {esc(nice_date(sb["as_of"]))}. {srcs}</p>
  </section>'''


def labs_html():
    blocks = []
    for lab in news["labs"]:
        if not lab["items"]:
            continue
        lis = "\n".join(
            f'<li><time datetime="{esc(i["date"] or "")}">{esc(nice_date(i["date"]))}</time><a href="{esc(i["url"])}" rel="noopener">{esc(i["title"])}</a></li>'
            for i in lab["items"])
        blocks.append(f'<div class="lab"><h3><a href="{esc(lab["home"])}" rel="noopener">{esc(lab["name"])}</a></h3><ul>{lis}</ul></div>')
    return "\n".join(blocks)


def subscribe_html():
    if SUBSCRIBE_FORM_ACTION:
        form = f'''<form action="{esc(SUBSCRIBE_FORM_ACTION)}" method="post" target="_blank">
          <input type="email" name="email" placeholder="you@example.com" required aria-label="Email address">
          <button class="btn si" type="submit">Subscribe</button>
        </form>
        <p class="muted" style="font-size:.9rem;margin-top:8px">One email a morning, the same six items. Unsubscribe in one click.</p>'''
    else:
        form = f'''<div class="btns" style="display:flex;gap:10px;flex-wrap:wrap">
          <a class="btn si" href="mailto:hello@made-with.si?subject=Subscribe%20to%20Welcome%20to%20SI&body=Please%20add%20me%20to%20the%20daily%20email.">Email me the briefing</a>
          <a class="btn" href="/feed.xml">RSS feed</a>
        </div>
        <p class="muted" style="font-size:.9rem;margin-top:8px">One email a morning once the newsletter starts; until then the RSS feed and Instagram carry every edition.</p>'''
    return f'''
  <section id="subscribe">
    <div class="subscribe">
      <div>
        <h2>Get it every morning</h2>
        <p class="muted" style="margin-top:8px;max-width:50ch">Six items, every line linked to the lab that said it, in your inbox or feed reader before 7:00 CET.</p>
      </div>
      <div>{form}</div>
    </div>
  </section>'''


def promo_html():
    return '''
  <section id="badge">
    <div class="promo">
      <a href="https://made-with.si/" rel="noopener"><img src="https://made-with.si/badges/made-with-si-black.svg" alt="Made with SI" width="143" height="32"></a>
      <p>Building with SI? There is a free badge for that, and a directory of everything that wears it.</p>
      <a class="btn" href="https://made-with.si/" rel="noopener">Get the badge</a>
    </div>
  </section>'''


COPY_JS = """<script>
document.addEventListener('click',function(e){var b=e.target.closest('[data-copy]');if(!b)return;
navigator.clipboard&&navigator.clipboard.writeText(b.getAttribute('data-copy')).then(function(){var t=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=t;},1500);});});
</script>"""


def edition_page(is_latest):
    banner = "" if is_latest else f'''<div class="edition-banner"><div class="wrap"><span>Edition of {esc(edition_date)} (archived)</span><a href="/">Read today's edition →</a></div></div>'''
    body = f'''{banner}
{masthead(home_link=not is_latest)}
{hero_html()}
<main class="wrap">
  <section id="today">
    <div class="sec-head">
      <div class="dateline">
        <span class="stamp">{esc(edition_date)}</span>
        <span>Updated <strong>{esc(gen_txt)}</strong></span>
        <span>Sources: {len([l for l in news["labs"] if l["items"]])} labs, {sum(len(l["items"]) for l in news["labs"])} posts{(", " + str(len(voices_list())) + " voices") if voices_list() else ""}</span>
        <a href="{esc(edition_url)}">Permanent link</a>
      </div>
      <h2>Today in SI</h2>
      <p class="muted">{esc(brief["edition_note"])}</p>
    </div>
    <div class="briefing">{briefing_html()}
    </div>{evening_block()}
  </section>
{voices_html()}
{share_html()}
{scoreboard_html()}
  <section id="labs">
    <div class="sec-head">
      <h2>From the labs</h2>
      <p class="muted">The latest posts from each lab's own newsroom or blog, newest first. Pulled automatically; titles are theirs.</p>
    </div>
    <div class="labs">{labs_html()}
    </div>
  </section>
{subscribe_html()}
{promo_html()}
</main>
{footer_html()}
{COPY_JS}'''
    title = "Welcome to SI" if is_latest else f"Welcome to SI – {nice_date_med(DATE)}"
    desc = f"Daily briefing on superintelligence (SI), read straight from the labs. Edition of {edition_date}: " + "; ".join(it["headline"] for it in items[:2]) + "."
    canonical = f"{BASE}/" if is_latest else edition_url
    og_img = f"{BASE}/social/{DATE}/wide.png"
    return document(title, desc, canonical, body, og_image=og_img, og_type="article" if not is_latest else "website")


def archive_page(editions):
    lis = "\n".join(
        f'<li><a href="/editions/{esc(e["date"])}/">{esc(e["title"])}</a><p>{esc(e.get("summary", ""))}</p></li>'
        for e in editions)
    body = f'''{masthead(home_link=True)}
<main class="wrap">
  <section>
    <div class="sec-head"><h2>Archive</h2><p class="muted">Every edition, newest first. Each one keeps its own link and card.</p></div>
    <ol class="archive">{lis}</ol>
  </section>
</main>
{footer_html()}'''
    return document("Welcome to SI – Archive", "All editions of the daily SI briefing, newest first.", f"{BASE}/editions/", body)


def about_page():
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("fetch_news", os.path.join(HERE, "fetch_news.py"))
        fn = importlib.util.module_from_spec(spec); spec.loader.exec_module(fn)
        srcs = "".join(f'<li><a href="{esc(s["home"])}" rel="noopener">{esc(s["name"])}</a></li>' for s in fn.SOURCES)
    except Exception:
        srcs = "".join(f'<li><a href="{esc(l["home"])}" rel="noopener">{esc(l["name"])}</a></li>' for l in news["labs"])
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("fetch_voices", os.path.join(HERE, "fetch_voices.py"))
        fv = importlib.util.module_from_spec(spec); spec.loader.exec_module(fv)
        n_accounts = len(fv.BLUESKY)
        essays = "".join(f'<li>{esc(e["outlet"])} ({esc(e["who"])})</li>' for e in fv.ESSAYS)
        press = ", ".join(p["outlet"] for p in fv.PRESS)
    except Exception:
        n_accounts, essays, press = 115, "", "MIT Technology Review, The Verge, Ars Technica, 404 Media, WIRED"
    body = f'''{masthead(home_link=True)}
<main class="wrap">
  <section>
    <div class="prose">
      <h2>How Welcome to SI is made</h2>
      <p>Every morning before 7:00 CET a script collects the newest posts from the labs' own newsrooms and blogs, and an editor model (Claude) picks the five or six that matter, reads each source page and writes the items from the facts in it: numbers, dates, names. Nothing here is a rewrite of someone else's rewrite. Around 18:00 CET a second pass adds anything the labs published during the day as an evening update.</p>
      <h2 id="voices">Voices</h2>
      <p>"Voices" is the day's conversation around the news: what researchers, founders, policy people and reporters said, in their own words. A second script reads, every day and without any paid API, about {n_accounts} named accounts on Bluesky, {len(fv.ESSAYS) if essays else 26} newsletters and blogs, the AI desks of {esc(press)}, the Hacker News front page and Hugging Face's community-voted daily papers. The editor model picks five to eight entries. Quotes are verbatim, never trimmed into a different meaning, and every one links to the original; where we add context it is set in grey and is ours. We do not read X: its API is pay-per-post and we don't scrape.</p>
      <p>Newsletters and blogs we read:</p>
      <ul>{essays}</ul>
      <h2>The rules</h2>
      <ul>
        <li><strong>Primary sources only.</strong> A lab blog, a newsroom post, a paper, a government page. If a story has no primary source, it is left out.</li>
        <li><strong>Every line linked.</strong> Each item names the organisation that said it and links to where it said it.</li>
        <li><strong>No hype words.</strong> No "revolutionary", no "game-changing". Specific headlines, British English.</li>
        <li><strong>The scoreboard moves only on evidence.</strong> "Who says SI" changes when there is a primary-source fact: a company blog, an earnings-call transcript, an official page.</li>
      </ul>
      <h2>Sources we read every day</h2>
      <ul>{srcs}</ul>
      <h2>Why "SI"</h2>
      <p>On 29 September 2026 a US executive order made "Super Intelligence" and "SI" the official terms for federal agencies. Slovenia's country domain is .si. This page tracks what the labs actually publish, whatever they call it, and keeps a running tally of who has adopted the new word.</p>
      <h2>Automation, openly</h2>
      <p>The collector, the renderer and the social cards are plain Python in a public repository; the editorial pass runs on a schedule and commits each edition to the archive. Mistakes happen; write to <strong>hello@made-with.si</strong> and we correct the edition and note it.</p>
      <h2>Who</h2>
      <p>Welcome to SI is published by Infinit d.o.o., an e-commerce company in Ljubljana, Slovenia, alongside <a href="https://made-with.si/" rel="noopener">made-with.si</a>, the free badge and directory for things built with SI.</p>
    </div>
  </section>
</main>
{footer_html()}'''
    return document("How Welcome to SI is made", "Sources, rules and automation behind the daily SI briefing.", f"{BASE}/about.html", body)


# ---------------------------------------------------------------- write
def main():
    # editions registry
    ed_path = os.path.join(HERE, "editions.json")
    editions = json.load(open(ed_path, encoding="utf-8")) if os.path.exists(ed_path) else []
    entry = next((e for e in editions if e["date"] == DATE), None)
    summary = "; ".join(it["headline"] for it in items[:3])
    if entry is None:
        entry = {"date": DATE}
        editions.append(entry)
    entry.update({"title": f"Today in SI, {edition_date}", "summary": summary, "url": edition_url})
    entry.setdefault("description", summary)
    entry.setdefault("image", f"{BASE}/social/{DATE}/wide.png")
    editions.sort(key=lambda e: e["date"], reverse=True)
    with open(ed_path, "w", encoding="utf-8") as fh:
        json.dump(editions, fh, ensure_ascii=False, indent=1)

    # register of voices already published, so fetch_voices.py can flag them and no quote is repeated
    used_path = os.path.join(HERE, "voices_used.json")
    used = json.load(open(used_path, encoding="utf-8")) if os.path.exists(used_path) else {}
    for v in voices_list():
        if v.get("url"):
            used.setdefault(v["url"], DATE)
    with open(used_path, "w", encoding="utf-8") as fh:
        json.dump(used, fh, ensure_ascii=False, indent=1)

    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(edition_page(is_latest=True))
    ed_dir = os.path.join(SITE, "editions", DATE)
    os.makedirs(ed_dir, exist_ok=True)
    with open(os.path.join(ed_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(edition_page(is_latest=False))
    with open(os.path.join(SITE, "editions", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(archive_page(editions))
    with open(os.path.join(SITE, "about.html"), "w", encoding="utf-8") as fh:
        fh.write(about_page())

    shutil.copy(os.path.join(HERE, "news.json"), os.path.join(SITE, "news.json"))
    with open(os.path.join(SITE, "robots.txt"), "w") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    urls = [(f"{BASE}/", DATE, "daily"), (f"{BASE}/editions/", DATE, "daily"), (f"{BASE}/about.html", DATE, "monthly")]
    urls += [(e["url"], e["date"], "never") for e in editions]
    with open(os.path.join(SITE, "sitemap.xml"), "w") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u, d, f in urls:
            fh.write(f'<url><loc>{esc(u)}</loc><lastmod>{d}</lastmod><changefreq>{f}</changefreq></url>\n')
        fh.write('</urlset>\n')
    print("rendered index.html, editions/%s/, editions/index.html, about.html (%d editions)" % (DATE, len(editions)))


if __name__ == "__main__":
    main()
