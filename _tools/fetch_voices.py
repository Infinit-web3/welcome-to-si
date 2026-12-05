"""Collect what influential AI people and outlets said today, from free public sources, into voices_raw.json.

No API keys, no paid tiers:
  * Bluesky      public AppView API (public.api.bsky.app) – ~115 researchers, founders, writers, journalists, orgs
  * Essays       RSS/Atom of named writers (Import AI, Interconnects, One Useful Thing, Simon Willison, Zvi, ...)
  * Press        RSS of AI desks (MIT Technology Review, The Verge, Ars Technica, 404 Media, Wired, Platformer)
  * Hacker News  official Firebase API – AI stories on the front page
  * Papers       Hugging Face daily papers (community upvotes) + arXiv IDs people linked to today
  * Reddit       r/MachineLearning + r/LocalLLaMA top of day (public JSON; skipped quietly when Reddit blocks the IP)

Usage: python3 fetch_voices.py [--hours 36] [out.json]
The editor model reads the output and picks 5–8 entries for briefing.json["voices"]; nothing here is published as-is.
"""
import json, re, sys, html, datetime as dt, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
import importlib.util, os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("fetch_news", os.path.join(HERE, "fetch_news.py"))
fn = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fn)   # reuse get/parse_feed/strip_html/short

UA = "welcome-to-si/1.0 (+https://welcome-to.si; hello@made-with.si)"
BSKY = "https://public.api.bsky.app/xrpc"
HOURS = 36
for i, a in enumerate(sys.argv):
    if a == "--hours" and i + 1 < len(sys.argv):
        HOURS = int(sys.argv[i + 1])
OUT = next((a for a in sys.argv[1:] if a.endswith(".json")), os.path.join(HERE, "voices_raw.json"))
NOW = dt.datetime.now(dt.timezone.utc)
CUTOFF = NOW - dt.timedelta(hours=HOURS)

# ------------------------------------------------------------------ who we read
# (handle, display name, group). Verified against the public API on 2026-12-04; a handle that stops
# resolving is skipped and reported in "errors", so a rename never breaks the run.
BLUESKY = [
    # researchers and lab people
    ("yann-lecun.bsky.social", "Yann LeCun", "research"), ("karpathy.bsky.social", "Andrej Karpathy", "research"),
    ("howard.fm", "Jeremy Howard", "research"), ("thomwolf.bsky.social", "Thomas Wolf", "research"),
    ("clem.hf.co", "Clem Delangue", "research"), ("julien-c.hf.co", "Julien Chaumond", "research"),
    ("chrmanning.bsky.social", "Christopher Manning", "research"), ("mmitchell.bsky.social", "Margaret Mitchell", "research"),
    ("emilymbender.bsky.social", "Emily M. Bender", "research"), ("garymarcus.bsky.social", "Gary Marcus", "research"),
    ("randomwalker.bsky.social", "Arvind Narayanan", "research"), ("sayash.bsky.social", "Sayash Kapoor", "research"),
    ("yoshuabengio.bsky.social", "Yoshua Bengio", "research"), ("melaniemitchell.bsky.social", "Melanie Mitchell", "research"),
    ("hardmaru.bsky.social", "David Ha", "research"), ("soumithchintala.bsky.social", "Soumith Chintala", "research"),
    ("jeffdean.bsky.social", "Jeff Dean", "research"), ("petar-v.bsky.social", "Petar Veličković", "research"),
    ("mmbronstein.bsky.social", "Michael Bronstein", "research"), ("egrefen.bsky.social", "Edward Grefenstette", "research"),
    ("tkipf.bsky.social", "Thomas Kipf", "research"), ("sirbayes.bsky.social", "Kevin Murphy", "research"),
    ("zacharylipton.bsky.social", "Zachary Lipton", "research"), ("markriedl.bsky.social", "Mark Riedl", "research"),
    ("natolambert.bsky.social", "Nathan Lambert", "research"), ("kylelo.bsky.social", "Kyle Lo", "research"),
    ("soldaini.net", "Luca Soldaini", "research"), ("nlpnoah.bsky.social", "Noah A. Smith", "research"),
    ("yoavgo.bsky.social", "Yoav Goldberg", "research"), ("kyunghyuncho.bsky.social", "Kyunghyun Cho", "research"),
    ("stellaathena.bsky.social", "Stella Biderman", "research"), ("sarahooker.bsky.social", "Sara Hooker", "research"),
    ("rasbt.bsky.social", "Sebastian Raschka", "research"), ("eugeneyan.com", "Eugene Yan", "research"),
    ("hamel.bsky.social", "Hamel Husain", "research"), ("merve.bsky.social", "Merve Noyan", "research"),
    ("osanseviero.bsky.social", "Omar Sanseviero", "research"), ("andrewgwils.bsky.social", "Andrew Gordon Wilson", "research"),
    ("alexdimakis.bsky.social", "Alex Dimakis", "research"), ("rao2z.bsky.social", "Subbarao Kambhampati", "research"),
    ("tdietterich.bsky.social", "Thomas Dietterich", "research"), ("drfeifei.bsky.social", "Fei-Fei Li", "research"),
    ("deliprao.bsky.social", "Delip Rao", "research"), ("timnitgebru.blacksky.app", "Timnit Gebru", "research"),
    ("abeba.blacksky.app", "Abeba Birhane", "research"), ("alexhanna.bsky.social", "Alex Hanna", "research"),
    ("katecrawford.bsky.social", "Kate Crawford", "research"), ("meredithmeredith.bsky.social", "Meredith Whittaker", "research"),
    ("hlntnr.bsky.social", "Helen Toner", "policy"), ("milesbrundage.bsky.social", "Miles Brundage", "policy"),
    ("jackclarksf.bsky.social", "Jack Clark", "research"), ("alexalbert.bsky.social", "Alex Albert", "research"),
    ("arthurmensch.bsky.social", "Arthur Mensch", "research"), ("aidangomez.bsky.social", "Aidan Gomez", "research"),
    ("dhruvbatra.bsky.social", "Dhruv Batra", "research"), ("sh-reya.bsky.social", "Shreya Shankar", "research"),
    ("swyx.io", "swyx", "writer"), ("altryne.bsky.social", "Alex Volkov", "writer"), ("thezvi.bsky.social", "Zvi Mowshowitz", "writer"),
    ("garrisonlovely.bsky.social", "Garrison Lovely", "writer"), ("binarybits.bsky.social", "Timothy B. Lee", "writer"),
    ("shakeelhashim.com", "Shakeel Hashim", "writer"), ("emollick.bsky.social", "Ethan Mollick", "writer"),
    ("simonwillison.net", "Simon Willison", "writer"), ("ristouuk.bsky.social", "Risto Uuk", "policy"),
    ("firstadopter.bsky.social", "Tae Kim", "writer"), ("nutlope.bsky.social", "Hassan El Mghari", "research"),
    # journalists
    ("karenhao.bsky.social", "Karen Hao", "press"), ("kevinroose.com", "Kevin Roose", "press"),
    ("caseynewton.bsky.social", "Casey Newton", "press"), ("reckless.bsky.social", "Nilay Patel", "press"),
    ("alexeheath.com", "Alex Heath", "press"), ("tomwarren.co.uk", "Tom Warren", "press"),
    ("haydenfield.bsky.social", "Hayden Field", "press"), ("jasonkoebler.bsky.social", "Jason Koebler", "press"),
    ("emanuelmaiberg.bsky.social", "Emanuel Maiberg", "press"), ("matteowong.bsky.social", "Matteo Wong", "press"),
    ("melissahei.bsky.social", "Melissa Heikkilä", "press"), ("rachelmetz.bsky.social", "Rachel Metz", "press"),
    ("parmy.bsky.social", "Parmy Olson", "press"), ("davelee.me", "Dave Lee", "press"),
    ("kantrowitz.bsky.social", "Alex Kantrowitz", "press"), ("inafried.bsky.social", "Ina Fried", "press"),
    ("stevenlevy.bsky.social", "Steven Levy", "press"), ("zoeschiffer.bsky.social", "Zoë Schiffer", "press"),
    ("kylierobison.com", "Kylie Robison", "press"), ("sharongoldman.bsky.social", "Sharon Goldman", "press"),
    ("bcmerchant.bsky.social", "Brian Merchant", "press"), ("parismarx.com", "Paris Marx", "press"),
    ("edzitron.com", "Ed Zitron", "press"), ("karaswisher.bsky.social", "Kara Swisher", "press"),
    ("dylanmatt.bsky.social", "Dylan Matthews", "press"), ("wordyard.com", "Scott Rosenberg", "press"),
    # organisations
    ("hf.co", "Hugging Face", "org"), ("ai2.bsky.social", "Ai2", "org"), ("eleutherai.bsky.social", "EleutherAI", "org"),
    ("sakanaai.bsky.social", "Sakana AI", "org"), ("msftresearch.bsky.social", "Microsoft Research", "org"),
    ("microsoft.com", "Microsoft", "org"), ("anthropic.com", "Anthropic", "org"), ("cohere.com", "Cohere", "org"),
    ("stanfordhai.bsky.social", "Stanford HAI", "org"), ("mozilla.ai", "Mozilla.ai", "org"),
    ("ainowinstitute.bsky.social", "AI Now Institute", "org"), ("dairinstitute.bsky.social", "DAIR Institute", "org"),
    ("epochai.bsky.social", "Epoch AI", "org"), ("metr.org", "METR", "org"), ("futureoflife.org", "Future of Life Institute", "org"),
    ("replicate.com", "Replicate", "org"), ("stabilityai.bsky.social", "Stability AI", "org"),
    ("technologyreview.com", "MIT Technology Review", "press"), ("theinformation.com", "The Information", "press"),
    ("404media.co", "404 Media", "press"), ("theverge.com", "The Verge", "press"), ("arstechnica.com", "Ars Technica", "press"),
    ("wired.com", "WIRED", "press"), ("nature.com", "Nature", "press"), ("science.org", "Science", "press"),
]

# Named writers: essays and newsletters (RSS/Atom). "who" is the byline we print.
ESSAYS = [
    {"who": "Jack Clark", "outlet": "Import AI", "url": "https://jack-clark.net/feed/"},
    {"who": "Nathan Lambert", "outlet": "Interconnects", "url": "https://www.interconnects.ai/feed"},
    {"who": "Ethan Mollick", "outlet": "One Useful Thing", "url": "https://www.oneusefulthing.org/feed"},
    {"who": "Simon Willison", "outlet": "simonwillison.net", "url": "https://simonwillison.net/atom/entries/"},
    {"who": "Zvi Mowshowitz", "outlet": "Don't Worry About the Vase", "url": "https://thezvi.substack.com/feed"},
    {"who": "swyx & Alessio", "outlet": "Latent Space", "url": "https://www.latent.space/feed"},
    {"who": "Arvind Narayanan & Sayash Kapoor", "outlet": "AI Snake Oil", "url": "https://www.aisnakeoil.com/feed"},
    {"who": "Timothy B. Lee", "outlet": "Understanding AI", "url": "https://www.understandingai.org/feed"},
    {"who": "Dean W. Ball", "outlet": "Hyperdimensional", "url": "https://www.hyperdimensional.co/feed"},
    {"who": "Shakeel Hashim", "outlet": "Transformer", "url": "https://www.transformernews.ai/feed"},
    {"who": "Gary Marcus", "outlet": "Marcus on AI", "url": "https://garymarcus.substack.com/feed"},
    {"who": "Azeem Azhar", "outlet": "Exponential View", "url": "https://www.exponentialview.co/feed"},
    {"who": "Sebastian Raschka", "outlet": "Ahead of AI", "url": "https://magazine.sebastianraschka.com/feed"},
    {"who": "Lilian Weng", "outlet": "Lil'Log", "url": "https://lilianweng.github.io/index.xml"},
    {"who": "Andrej Karpathy", "outlet": "karpathy.bearblog.dev", "url": "https://karpathy.bearblog.dev/feed/"},
    {"who": "Chip Huyen", "outlet": "huyenchip.com", "url": "https://huyenchip.com/feed.xml"},
    {"who": "Eugene Yan", "outlet": "eugeneyan.com", "url": "https://eugeneyan.com/rss/"},
    {"who": "Hamel Husain", "outlet": "hamel.dev", "url": "https://hamel.dev/index.xml"},
    {"who": "Jordan Schneider", "outlet": "ChinaTalk", "url": "https://www.chinatalk.media/feed"},
    {"who": "Alberto Romero", "outlet": "The Algorithmic Bridge", "url": "https://www.thealgorithmicbridge.com/feed"},
    {"who": "Dwarkesh Patel", "outlet": "Dwarkesh Podcast", "url": "https://www.dwarkesh.com/feed"},
    {"who": "Dylan Patel", "outlet": "SemiAnalysis", "url": "https://newsletter.semianalysis.com/feed"},
    {"who": "Nathan Benaich", "outlet": "Air Street Press", "url": "https://nathanbenaich.substack.com/feed"},
    {"who": "Last Week in AI", "outlet": "Last Week in AI", "url": "https://lastweekin.ai/feed"},
    {"who": "Casey Newton", "outlet": "Platformer", "url": "https://www.platformer.news/rss/"},
    {"who": "Alignment Forum", "outlet": "AI Alignment Forum", "url": "https://www.alignmentforum.org/feed.xml"},
]
PRESS = [
    {"outlet": "MIT Technology Review", "url": "https://www.technologyreview.com/topic/artificial-intelligence/feed"},
    {"outlet": "The Verge", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"},
    {"outlet": "Ars Technica", "url": "https://arstechnica.com/ai/feed/"},
    {"outlet": "404 Media", "url": "https://www.404media.co/rss/"},
    {"outlet": "WIRED", "url": "https://www.wired.com/feed/tag/ai/latest/rss"},
]
REDDIT = ["MachineLearning", "LocalLLaMA", "artificial"]

AI_RE = re.compile(r"\b(AI|A\.I\.|SI|superintelligen\w*|super.intelligence|LLMs?|GPT\S*|Claude|Gemini|Llama|Qwen|Mistral|DeepSeek|Grok|"
                   r"OpenAI|Anthropic|DeepMind|Nvidia|NVIDIA|Hugging Face|transformers?|neural|machine learning|deep learning|"
                   r"diffusion|RLHF|alignment|AGI|chatbots?|Copilot|inference|GPUs?|TPUs?|tokens?|agents?|agentic|foundation model|"
                   r"frontier model|benchmark|open.weights?|fine.tun\w+|reasoning model|datacent\w+|compute)\b")
ARXIV_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})(?:v\d+)?", re.I)
errors = []


def jget(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def iso(d):
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def ai_flag(s):
    return bool(AI_RE.search(s or ""))


# ------------------------------------------------------------------ Bluesky
def bsky_author(entry):
    handle, name, group = entry
    try:
        d = jget(f"{BSKY}/app.bsky.feed.getAuthorFeed?actor={urllib.parse.quote(handle)}&limit=30&filter=posts_no_replies")
    except urllib.error.HTTPError as e:
        errors.append(f"bluesky {handle}: HTTP {e.code}"); return []
    except Exception as e:
        errors.append(f"bluesky {handle}: {e}"); return []
    out = []
    for f in d.get("feed", []):
        if f.get("reason"):            # repost of someone else – not their words
            continue
        p = f.get("post") or {}
        rec = p.get("record") or {}
        if rec.get("reply"):
            continue
        try:
            when = dt.datetime.fromisoformat(rec.get("createdAt", "").replace("Z", "+00:00"))
        except Exception:
            continue
        if when < CUTOFF:
            continue
        text = rec.get("text", "")
        links = []
        for fac in rec.get("facets") or []:
            for feat in fac.get("features") or []:
                if feat.get("$type") == "app.bsky.richtext.facet#link" and feat.get("uri"):
                    links.append(feat["uri"])
        emb = rec.get("embed") or {}
        ext = emb.get("external") or (emb.get("media") or {}).get("external")
        ext_title = ""
        if ext and ext.get("uri"):
            links.append(ext["uri"]); ext_title = ext.get("title", "")
        rkey = p["uri"].rsplit("/", 1)[-1]
        likes, reposts, replies, quotes = (p.get("likeCount", 0), p.get("repostCount", 0), p.get("replyCount", 0), p.get("quoteCount", 0))
        out.append({
            "who": p.get("author", {}).get("displayName") or name, "handle": handle, "group": group,
            "text": text, "link_title": ext_title, "links": list(dict.fromkeys(links)),
            "url": f"https://bsky.app/profile/{handle}/post/{rkey}", "when": iso(when),
            "likes": likes, "reposts": reposts, "replies": replies, "quotes": quotes,
            "score": likes + 2 * reposts + 2 * quotes + replies,
            "ai": ai_flag(text + " " + ext_title),
        })
    return out


def bluesky():
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(bsky_author, BLUESKY))
    posts = [p for r in res for p in r]
    posts.sort(key=lambda p: (p["ai"], p["score"]), reverse=True)
    return posts


# ------------------------------------------------------------------ RSS (essays, press)
def feed_items(url, hours):
    raw = fn.get(url)
    items = fn.parse_feed(raw)
    cutoff = NOW - dt.timedelta(hours=hours)
    out = []
    for it in items:
        if not it["title"] or not it["url"]:
            continue
        if it["date"] and it["date"] < cutoff:
            continue
        if not it["date"]:
            continue
        out.append({"title": it["title"], "url": it["url"], "when": iso(it["date"]), "summary": it["summary"]})
    return out


def essays():
    out = []
    def one(src):
        try:
            for it in feed_items(src["url"], max(HOURS, 48))[:3]:
                it.update({"who": src["who"], "outlet": src["outlet"]}); out.append(it)
        except Exception as e:
            errors.append(f"essay {src['outlet']}: {e}")
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(one, ESSAYS))
    out.sort(key=lambda x: x["when"], reverse=True)
    return out


def press():
    out = []
    def one(src):
        try:
            for it in feed_items(src["url"], min(HOURS, 24))[:6]:
                it.update({"outlet": src["outlet"]}); out.append(it)
        except Exception as e:
            errors.append(f"press {src['outlet']}: {e}")
    with ThreadPoolExecutor(max_workers=5) as ex:
        list(ex.map(one, PRESS))
    out.sort(key=lambda x: x["when"], reverse=True)
    return out


# ------------------------------------------------------------------ Hacker News
def hackernews():
    try:
        ids = jget("https://hacker-news.firebaseio.com/v0/topstories.json")[:120]
    except Exception as e:
        errors.append(f"hn: {e}"); return []
    def item(i):
        try:
            return jget(f"https://hacker-news.firebaseio.com/v0/item/{i}.json")
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=12) as ex:
        items = [x for x in ex.map(item, ids) if x]
    out = []
    for it in items:
        if it.get("type") != "story" or it.get("dead") or it.get("deleted"):
            continue
        title, url = it.get("title", ""), it.get("url", "")
        if not (ai_flag(title) or re.search(r"(openai|anthropic|deepmind|huggingface|arxiv|mistral|nvidia|ollama|llama)", url, re.I)):
            continue
        when = dt.datetime.fromtimestamp(it.get("time", 0), dt.timezone.utc)
        if when < NOW - dt.timedelta(hours=max(HOURS, 24)):
            continue
        out.append({"title": title, "url": url or f"https://news.ycombinator.com/item?id={it['id']}",
                    "hn_url": f"https://news.ycombinator.com/item?id={it['id']}", "points": it.get("score", 0),
                    "comments": it.get("descendants", 0), "when": iso(when)})
    out.sort(key=lambda x: x["points"], reverse=True)
    return out[:20]


# ------------------------------------------------------------------ papers
def papers(bsky_posts, hn_items):
    out, seen = [], set()
    try:
        for d in jget("https://huggingface.co/api/daily_papers?limit=40"):
            p = d.get("paper") or {}
            pid = p.get("id")
            if not pid or pid in seen:
                continue
            seen.add(pid)
            out.append({"id": pid, "title": p.get("title", "").strip(), "url": f"https://arxiv.org/abs/{pid}",
                        "hf_url": f"https://huggingface.co/papers/{pid}", "upvotes": p.get("upvotes", 0),
                        "authors": [a.get("name") for a in (p.get("authors") or [])[:4]],
                        "summary": fn.short(p.get("summary") or p.get("ai_summary") or "", 300),
                        "when": p.get("publishedAt"), "via": "huggingface daily papers"})
    except Exception as e:
        errors.append(f"hf papers: {e}")
    # arXiv IDs people actually linked to today
    mentioned = {}
    for p in bsky_posts:
        for l in p.get("links", []):
            for m in ARXIV_RE.findall(l):
                mentioned.setdefault(m, []).append(p["who"])
    for h in hn_items:
        for m in ARXIV_RE.findall(h.get("url", "")):
            mentioned.setdefault(m, []).append("Hacker News")
    new_ids = [i for i in mentioned if i not in seen][:15]
    if new_ids:
        try:
            raw = fn.get("https://export.arxiv.org/api/query?id_list=" + ",".join(new_ids) + "&max_results=20")
            import xml.etree.ElementTree as ET
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for e in ET.fromstring(raw).findall("a:entry", ns):
                aid = (e.findtext("a:id", "", ns) or "").rsplit("/", 1)[-1]
                aid = re.sub(r"v\d+$", "", aid)
                out.append({"id": aid, "title": re.sub(r"\s+", " ", e.findtext("a:title", "", ns)).strip(),
                            "url": f"https://arxiv.org/abs/{aid}", "upvotes": 0,
                            "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)[:4]],
                            "summary": fn.short(e.findtext("a:summary", "", ns), 300), "when": e.findtext("a:published", "", ns),
                            "via": "linked by " + ", ".join(dict.fromkeys(mentioned.get(aid, [])))})
        except Exception as e:
            errors.append(f"arxiv: {e}")
    for o in out:
        o["mentioned_by"] = list(dict.fromkeys(mentioned.get(o["id"], [])))
    out.sort(key=lambda x: (len(x["mentioned_by"]), x["upvotes"]), reverse=True)
    return out[:15]


# ------------------------------------------------------------------ Reddit (best effort)
def reddit():
    out = []
    for sub in REDDIT:
        try:
            d = jget(f"https://www.reddit.com/r/{sub}/top.json?t=day&limit=10")
        except Exception as e:
            errors.append(f"reddit r/{sub}: {str(e)[:60]} (skipped)")
            continue
        for c in d.get("data", {}).get("children", []):
            p = c.get("data", {})
            out.append({"sub": sub, "title": p.get("title", ""), "url": "https://www.reddit.com" + p.get("permalink", ""),
                        "link": p.get("url_overridden_by_dest") or "", "points": p.get("score", 0), "comments": p.get("num_comments", 0),
                        "when": iso(dt.datetime.fromtimestamp(p.get("created_utc", 0), dt.timezone.utc))})
    out.sort(key=lambda x: x["points"], reverse=True)
    return out[:15]


# ------------------------------------------------------------------ excerpts (verbatim text for quoting)
def page_excerpt(url, n=1500):
    """First ~n characters of an article's body text, so the editor can quote verbatim without opening the page."""
    try:
        raw = fn.get(url, timeout=20)
    except Exception:
        return ""
    h = raw.decode("utf-8", "ignore")
    h = re.sub(r"<(script|style|nav|header|footer|aside|svg|form)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    m = re.search(r"<article[^>]*>(.*?)</article>", h, flags=re.S | re.I)
    body = m.group(1) if m and len(m.group(1)) > 800 else h
    body = re.sub(r"<br\s*/?>|</p>|</h\d>|</li>|</blockquote>", "\n", body, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", body))
    t = re.sub(r"[ \t ]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t).strip()
    # drop the typical Substack/menu preamble: start at the first paragraph longer than 120 chars
    paras = [p.strip() for p in t.split("\n") if p.strip()]
    start = next((i for i, p in enumerate(paras) if len(p) > 120), 0)
    return "\n".join(paras[start:])[:n]


def add_excerpts(es, hn, bs):
    skip = re.compile(r"(news\.ycombinator\.com|huggingface\.co|github\.com|arxiv\.org|youtube\.com|x\.com|twitter\.com)", re.I)
    targets = [(e, e["url"]) for e in es[:14]] + [(h, h["url"]) for h in hn[:8] if not skip.search(h["url"])]
    # Bluesky posts that link to an article: fetch the article too (top AI posts with a link)
    for p in [p for p in bs if p.get("ai") and p.get("links") and not skip.search(p["links"][0])][:10]:
        targets.append((p, p["links"][0]))
    def one(t):
        obj, url = t
        obj["excerpt"] = page_excerpt(url)
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(one, targets))
    return sum(1 for o, _ in targets if o.get("excerpt"))


def main():
    print(f"window: last {HOURS} h (since {iso(CUTOFF)})", file=sys.stderr)
    bs = bluesky()
    print(f"bluesky: {len(bs)} posts from {len({p['handle'] for p in bs})} accounts", file=sys.stderr)
    es = essays(); print(f"essays: {len(es)}", file=sys.stderr)
    pr = press(); print(f"press: {len(pr)}", file=sys.stderr)
    hn = hackernews(); print(f"hacker news: {len(hn)}", file=sys.stderr)
    pa = papers(bs, hn); print(f"papers: {len(pa)}", file=sys.stderr)
    rd = reddit(); print(f"reddit: {len(rd)}", file=sys.stderr)

    blocked = sum("403" in e or "Tunnel" in e or "Forbidden" in e for e in errors)
    if len(bs) + len(es) + len(hn) == 0 and blocked >= 10 and os.path.exists(OUT):
        # This environment cannot reach the sources. Keep the file a GitHub Action (or an earlier run) left in the
        # repo instead of overwriting it with an empty one.
        try:
            prev = json.load(open(OUT, encoding="utf-8"))
            print(f"NETWORK BLOCKED here ({blocked} hosts refused). Kept the existing {OUT} generated {prev.get('generated')} "
                  f"with {len(prev.get('bluesky', []))} bluesky / {len(prev.get('essays', []))} essays / {len(prev.get('hn', []))} hn.", file=sys.stderr)
            return
        except Exception:
            pass

    n_ex = add_excerpts(es, hn, bs); print(f"excerpts: {n_ex}", file=sys.stderr)
    # flag anything already published in an earlier edition (render.py keeps voices_used.json)
    used_path = os.path.join(HERE, "voices_used.json")
    used = {}
    if os.path.exists(used_path):
        try:
            used = json.load(open(used_path, encoding="utf-8"))
        except Exception:
            used = {}
    n_used = 0
    for coll in (bs, es, pr, hn, pa):
        for it in coll:
            if it.get("url") in used or any(l in used for l in it.get("links", [])):
                it["used"] = used.get(it.get("url")) or next(used[l] for l in it.get("links", []) if l in used)
                n_used += 1
    if n_used:
        print(f"already used in earlier editions: {n_used} (flagged 'used')", file=sys.stderr)
    data = {"generated": iso(NOW), "window_hours": HOURS,
            "accounts": len(BLUESKY), "bluesky": bs[:80], "essays": es, "press": pr[:25], "hn": hn, "papers": pa, "reddit": rd,
            "errors": errors}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    if errors:
        print(f"{len(errors)} source errors (see 'errors' in the file)", file=sys.stderr)
    print(f"wrote {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
