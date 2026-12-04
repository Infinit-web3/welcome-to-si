"""Render welcome-to.si from news.json + briefing.json.

Lives in _tools/. Reads _tools/news.json + _tools/briefing.json and writes the site files to the repo root:
  index.html, news.json, robots.txt, sitemap.xml
"""
import json, os, html, datetime as dt, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
news = json.load(open(os.path.join(HERE, "news.json"), encoding="utf-8"))
brief = json.load(open(os.path.join(HERE, "briefing.json"), encoding="utf-8"))

def esc(s):
    return html.escape(s or "", quote=True)

def nice_date(iso, long=False):
    if not iso:
        return ""
    d = dt.date.fromisoformat(iso[:10])
    return d.strftime("%A, %-d %B %Y") if long else d.strftime("%-d %b")

gen = dt.datetime.strptime(news["generated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
try:
    from zoneinfo import ZoneInfo
    gen_local = gen.astimezone(ZoneInfo("Europe/Ljubljana"))
    gen_txt = gen_local.strftime("%-d %b %Y, %H:%M") + " CET"
except Exception:
    gen_txt = gen.strftime("%-d %b %Y, %H:%M UTC")

edition_date = nice_date(brief["date"], long=True)

brief_items = []
for it in brief["items"]:
    srcs = " ".join(f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["label"])}</a>' for s in it["sources"])
    brief_items.append(f'''
      <article class="item">
        <span class="chip">{esc(it["lab"])}</span>
        <h3>{esc(it["headline"])}</h3>
        <p>{esc(it["body"])}</p>
        <p class="src">{srcs}</p>
      </article>''')
brief_html = "\n".join(brief_items)

sb = brief.get("scoreboard")
sb_html = ""
if sb:
    def rows(lst):
        return "\n".join(f'<li><strong>{esc(r["who"])}</strong><span>{esc(r["note"])}</span></li>' for r in lst)
    sb_srcs = " ".join(f'<a href="{esc(s["url"])}" rel="noopener">{esc(s["label"])}</a>' for s in sb["sources"])
    sb_html = f'''
  <section id="scoreboard">
    <div class="sec-head">
      <h2>Who is saying SI</h2>
      <p class="muted">{esc(sb["intro"])}</p>
    </div>
    <div class="board">
      <div class="col yes">
        <h3>Switched</h3>
        <ul>{rows(sb["adopted"])}</ul>
      </div>
      <div class="col no">
        <h3>Still AI</h3>
        <ul>{rows(sb["holding"])}</ul>
      </div>
    </div>
    <p class="src">As of {esc(nice_date(sb["as_of"]))}. {sb_srcs}</p>
  </section>'''

lab_blocks = []
for lab in news["labs"]:
    if not lab["items"]:
        continue
    lis = "\n".join(
        f'<li><time datetime="{esc(i["date"] or "")}">{esc(nice_date(i["date"]))}</time><a href="{esc(i["url"])}" rel="noopener">{esc(i["title"])}</a></li>'
        for i in lab["items"])
    lab_blocks.append(f'''
      <div class="lab">
        <h3><a href="{esc(lab["home"])}" rel="noopener">{esc(lab["name"])}</a></h3>
        <ul>{lis}</ul>
      </div>''')
labs_html = "\n".join(lab_blocks)

page = f'''<title>Welcome to SI</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<style>
/* Layout: a daily bulletin. One left-aligned column (max 1040px). The date is the product, so the masthead
   carries it large. Briefing items read top to bottom; lab headlines sit in a 3-column grid of plain lists. */
:root {{
  --paper: #ffffff;
  --paper-2: #f1f3f6;
  --ink: #0e1420;
  --ink-2: #596170;
  --line: #d9dde4;
  --si: #ffd400;
  --si-ink: #0e1420;
  --display: "Archivo", "Helvetica Neue", Arial, sans-serif;
  --body: "Archivo", "Helvetica Neue", Arial, sans-serif;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --paper: #0f131a; --paper-2: #181d26; --ink: #f2f4f7; --ink-2: #a7afbc; --line: #2b323e; --si: #ffd400; --si-ink: #0e1420;
    color-scheme: dark;
  }}
}}
:root[data-theme="dark"] {{
  --paper: #0f131a; --paper-2: #181d26; --ink: #f2f4f7; --ink-2: #a7afbc; --line: #2b323e; --si: #ffd400; --si-ink: #0e1420;
  color-scheme: dark;
}}
* {{ box-sizing: border-box; }}
[hidden] {{ display: none !important; }}
body {{ margin: 0; background: var(--paper); color: var(--ink); font-family: var(--body); font-size: 17px; line-height: 1.55; -webkit-font-smoothing: antialiased; }}
.wrap {{ max-width: 1040px; margin: 0 auto; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }}
a {{ color: inherit; }}
h1, h2, h3 {{ font-family: var(--display); margin: 0; line-height: 1.1; text-wrap: balance; }}
h1 {{ font-stretch: 125%; font-weight: 800; font-size: clamp(2.4rem, 7vw, 4.6rem); line-height: 0.95; letter-spacing: -0.01em; }}
h2 {{ font-stretch: 125%; font-weight: 800; font-size: clamp(1.6rem, 3.6vw, 2.3rem); }}
h3 {{ font-stretch: 100%; font-weight: 700; font-size: 1.3rem; line-height: 1.25; }}
p {{ margin: 0; }}
.muted {{ color: var(--ink-2); }}
:focus-visible {{ outline: 3px solid var(--si); outline-offset: 2px; }}

.mast {{ display: grid; gap: 18px; padding-block: 26px 30px; border-bottom: 3px solid var(--ink); }}
.mast-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 16px; flex-wrap: wrap; }}
.mast nav {{ display: flex; gap: 20px; flex-wrap: wrap; font-weight: 500; font-size: 0.95rem; }}
.mast nav a {{ text-decoration: none; }}
.mast nav a:hover {{ text-decoration: underline; text-underline-offset: 4px; }}
.dateline {{ display: flex; gap: 10px 28px; flex-wrap: wrap; align-items: center; color: var(--ink-2); font-size: 0.95rem; }}
.dateline strong {{ color: var(--ink); font-weight: 600; }}
.stamp {{ display: inline-block; background: var(--si); color: var(--si-ink); font-weight: 700; padding: 3px 10px; border-radius: 6px; font-size: 0.9rem; }}
.standfirst {{ max-width: 58ch; font-size: 1.15rem; line-height: 1.45; text-wrap: pretty; }}

section {{ padding-block: 48px; border-bottom: 1px solid var(--line); }}
.sec-head {{ display: grid; gap: 10px; margin-bottom: 28px; }}
.sec-head p {{ max-width: 62ch; text-wrap: pretty; }}

.briefing {{ display: grid; gap: 34px; max-width: 72ch; }}
.item {{ display: grid; gap: 10px; }}
.item p {{ text-wrap: pretty; }}
.chip {{ justify-self: start; display: inline-flex; align-items: center; height: 24px; padding: 0 9px; border-radius: 6px; background: var(--paper-2); font-size: 0.82rem; font-weight: 600; color: var(--ink-2); }}
.src {{ font-size: 0.9rem; color: var(--ink-2); display: flex; flex-wrap: wrap; gap: 6px 18px; }}
.src a {{ color: var(--ink); text-underline-offset: 3px; }}

.board {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }}
.col {{ border-top: 3px solid var(--ink); padding-top: 14px; }}
.col.yes {{ border-top-color: var(--si); }}
.col h3 {{ font-size: 1.05rem; margin-bottom: 10px; }}
.col ul {{ list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }}
.col li {{ display: grid; gap: 2px; font-size: 0.95rem; }}
.col li span {{ color: var(--ink-2); }}
#scoreboard .src {{ margin-top: 18px; }}

.labs {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 28px 32px; }}
.lab {{ min-width: 0; display: grid; gap: 10px; align-content: start; }}
.lab h3 {{ font-size: 1.05rem; padding-bottom: 8px; border-bottom: 2px solid var(--ink); }}
.lab h3 a {{ text-decoration: none; }}
.lab h3 a:hover {{ text-decoration: underline; text-underline-offset: 4px; }}
.lab ul {{ list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }}
.lab li {{ display: grid; grid-template-columns: 3.4em minmax(0, 1fr); gap: 8px; font-size: 0.95rem; line-height: 1.4; }}
.lab time {{ color: var(--ink-2); font-variant-numeric: tabular-nums; white-space: nowrap; }}
.lab a {{ text-decoration: none; }}
.lab a:hover {{ text-decoration: underline; text-underline-offset: 3px; }}

.promo {{ display: flex; gap: 20px 32px; align-items: center; flex-wrap: wrap; }}
.promo img {{ height: 32px; width: auto; }}
.promo p {{ max-width: 56ch; }}
.btn {{ display: inline-flex; align-items: center; min-height: 44px; padding: 0 18px; border-radius: 8px; border: 2px solid var(--ink); font-weight: 600; text-decoration: none; }}
.btn:hover {{ background: var(--ink); color: var(--paper); }}

footer {{ padding-block: 32px 48px; display: grid; gap: 12px; color: var(--ink-2); font-size: 0.95rem; }}
footer .addr {{ color: var(--ink); font-weight: 600; user-select: all; }}
footer p {{ max-width: 70ch; text-wrap: pretty; }}

@media (max-width: 860px) {{ .labs {{ grid-template-columns: 1fr 1fr; }} }}
@media (max-width: 560px) {{ .labs, .board {{ grid-template-columns: 1fr; }} section {{ padding-block: 36px; }} }}
</style>

<header class="wrap mast">
  <div class="mast-top">
    <h1>Welcome to SI</h1>
    <nav aria-label="Sections">
      <a href="#today">Today</a>
      <a href="#scoreboard">Who says SI</a>
      <a href="#labs">From the labs</a>
      <a href="https://made-with.si/" rel="noopener">The badge</a>
    </nav>
  </div>
  <p class="standfirst">What the labs said today, read straight from the labs. One page, updated daily, every line linked to the organisation that said it.</p>
  <div class="dateline">
    <span class="stamp">{esc(edition_date)}</span>
    <span>Updated <strong>{esc(gen_txt)}</strong></span>
    <span>Sources: {len([l for l in news["labs"] if l["items"]])} labs, {sum(len(l["items"]) for l in news["labs"])} posts</span>
  </div>
</header>

<main class="wrap">
  <section id="today">
    <div class="sec-head">
      <h2>Today in SI</h2>
      <p class="muted">{esc(brief["edition_note"])}</p>
    </div>
    <div class="briefing">{brief_html}
    </div>
  </section>
{sb_html}
  <section id="labs">
    <div class="sec-head">
      <h2>From the labs</h2>
      <p class="muted">The latest posts from each lab's own newsroom or blog, newest first. Pulled automatically; titles are theirs.</p>
    </div>
    <div class="labs">{labs_html}
    </div>
  </section>

  <section id="badge">
    <div class="promo">
      <a href="https://made-with.si/" rel="noopener"><img src="__BADGE_SRC__" alt="Made with SI" width="143" height="32"></a>
      <p>Building with SI? There is a free badge for that, and a directory of everything that wears it.</p>
      <a class="btn" href="https://made-with.si/" rel="noopener">Get the badge</a>
    </div>
  </section>
</main>

<footer class="wrap">
  <p>Welcome to SI is edited by hand each morning and links only to primary sources. Want it by email? Write to <span class="addr">hello@made-with.si</span> with the subject "Subscribe" and we will add you when the newsletter starts.</p>
  <p>Part of the SI family: made-with.si, generated-by.si, designed-by.si, driven-by.si, expert-in.si. Infinit d.o.o., Ljubljana, Slovenia. © 2026.</p>
</footer>
'''

page = page.replace("__BADGE_SRC__", "https://made-with.si/badges/made-with-si-black.svg")

marker = '<header class="wrap mast">'
head_part, body_part = page.split(marker, 1)
head_part = head_part.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '')
favicon = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='14' fill='%230e1420'/%3E"
           "%3Ctext x='32' y='43' text-anchor='middle' font-family='Arial Black,Arial,sans-serif' font-weight='900' font-size='30' fill='%23ffd400'%3ESI%3C/text%3E%3C/svg%3E")
desc = f"Daily briefing on superintelligence (SI), read straight from the labs. Edition of {edition_date}."
doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://welcome-to.si/">
<meta property="og:type" content="website">
<meta property="og:title" content="Welcome to SI">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="https://welcome-to.si/">
<meta property="og:image" content="https://welcome-to.si/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{favicon}">
<meta name="theme-color" content="#0e1420">
{head_part.strip()}
</head>
<body>
{marker}{body_part.strip()}
</body>
</html>
"""
site = os.path.dirname(HERE)  # repo root
with open(os.path.join(site, "index.html"), "w", encoding="utf-8") as fh:
    fh.write(doc)
shutil.copy(os.path.join(HERE, "news.json"), os.path.join(site, "news.json"))
with open(os.path.join(site, "robots.txt"), "w") as fh:
    fh.write("User-agent: *\nAllow: /\nSitemap: https://welcome-to.si/sitemap.xml\n")
with open(os.path.join(site, "sitemap.xml"), "w") as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
             f'<url><loc>https://welcome-to.si/</loc><lastmod>{brief["date"]}</lastmod><changefreq>daily</changefreq></url>\n</urlset>\n')
print("rendered", os.path.getsize(os.path.join(site, "index.html")), "bytes")
