"""Fetch latest items from primary AI-lab sources into news.json.

Usage: python3 fetch_news.py [out.json]
Sources: RSS/Atom feeds + the Anthropic news page (no feed). Primary sources only.
"""
import json, re, sys, html, datetime as dt, email.utils, urllib.request, subprocess, gzip
import xml.etree.ElementTree as ET

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36"
DAYS = 30
PER_SOURCE = 5

SOURCES = [
    {"id": "anthropic",   "name": "Anthropic",        "kind": "anthropic", "url": "https://www.anthropic.com/news",            "home": "https://www.anthropic.com/news"},
    {"id": "openai",      "name": "OpenAI",           "kind": "rss",       "url": "https://openai.com/news/rss.xml",            "home": "https://openai.com/news"},
    {"id": "deepmind",    "name": "Google DeepMind",  "kind": "rss",       "url": "https://deepmind.google/blog/rss.xml",       "home": "https://deepmind.google/blog"},
    {"id": "google",      "name": "Google",           "kind": "rss",       "url": "https://blog.google/technology/ai/rss/",     "home": "https://blog.google/technology/ai/"},
    {"id": "meta",        "name": "Meta",             "kind": "rss",       "url": "https://about.fb.com/news/feed/",            "home": "https://about.fb.com/news/",
     "filter": r"\b(AI|SI|Llama|superintelligence|super intelligence|model|agent)\b"},
    {"id": "microsoft",   "name": "Microsoft",        "kind": "rss",       "url": "https://news.microsoft.com/source/feed/",    "home": "https://news.microsoft.com/source/",
     "filter": r"\b(AI|SI|Copilot|Azure|OpenAI|superintelligence|super intelligence|model|agent)\b"},
    {"id": "nvidia",      "name": "NVIDIA",           "kind": "rss",       "url": "https://blogs.nvidia.com/feed/",             "home": "https://blogs.nvidia.com/"},
    {"id": "mistral",     "name": "Mistral AI",       "kind": "rss",       "url": "https://mistral.ai/rss.xml",                 "home": "https://mistral.ai/news"},
    {"id": "huggingface", "name": "Hugging Face",     "kind": "rss",       "url": "https://huggingface.co/blog/feed.xml",       "home": "https://huggingface.co/blog"},
]

def get(url, timeout=25):
    """Fetch with curl (handles gzip, redirects, odd servers); fall back to urllib."""
    try:
        r = subprocess.run(["curl", "-sS", "-L", "--compressed", "-m", str(timeout), "-A", UA,
                            "-H", "Accept: application/rss+xml, application/xml, text/xml, text/html;q=0.9, */*;q=0.8",
                            "-H", "Accept-Language: en-US,en;q=0.9", url], capture_output=True, check=True)
        raw = r.stdout
    except Exception:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return raw.lstrip(b"\xef\xbb\xbf \r\n\t")

def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()

def short(s, n=220):
    s = strip_html(s)
    if re.search(r"appeared first on", s):
        return ""
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:") + "…"

def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%d", "%b %d, %Y"):
        try:
            d = dt.datetime.strptime(s.replace("Z", "+0000"), fmt)
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d
        except Exception:
            continue
    return None

def text(el, *names):
    for n in names:
        for child in el:
            tag = child.tag.split("}")[-1]
            if tag == n:
                if n == "link" and child.get("href"):
                    return child.get("href")
                return (child.text or "").strip()
    return ""

def parse_feed(raw):
    root = ET.fromstring(raw)
    items = []
    if root.tag.endswith("rss") or root.tag == "rss":
        for it in root.iter("item"):
            items.append({
                "title": strip_html(text(it, "title")),
                "url": text(it, "link") or text(it, "guid"),
                "date": parse_date(text(it, "pubDate") or text(it, "date")),
                "summary": short(text(it, "description") or text(it, "encoded")),
            })
    else:  # Atom
        for it in root.iter("{http://www.w3.org/2005/Atom}entry"):
            link = ""
            for l in it.findall("{http://www.w3.org/2005/Atom}link"):
                if l.get("rel") in (None, "alternate"):
                    link = l.get("href"); break
            items.append({
                "title": strip_html(text(it, "title")),
                "url": link,
                "date": parse_date(text(it, "published") or text(it, "updated")),
                "summary": short(text(it, "summary") or text(it, "content")),
            })
    return items

def parse_anthropic(raw):
    """Anthropic has no feed. Each listing row carries a title link, an h3, a description and a <time>."""
    h = raw.decode("utf-8", "ignore")
    items = []
    for chunk in h.split('data-listing-row=')[1:]:
        chunk = chunk[:6000]
        href = re.search(r'title-link" href="(/news/[^"#?]+)"', chunk) or re.search(r'href="(/news/[^"#?]+)"', chunk)
        title = re.search(r'<h3[^>]*>(.*?)</h3>', chunk, re.S)
        date = re.search(r'<time>(.*?)</time>', chunk, re.S)
        desc = re.search(r'_description"[^>]*>.*?<p>(.*?)</p>', chunk, re.S)
        if not (href and title and date):
            continue
        items.append({"title": strip_html(title.group(1)), "url": "https://www.anthropic.com" + href.group(1),
                      "date": parse_date(strip_html(date.group(1))), "summary": short(desc.group(1)) if desc else ""})
    return items

def collect(src):
    try:
        raw = get(src["url"])
        items = parse_anthropic(raw) if src["kind"] == "anthropic" else parse_feed(raw)
    except Exception as e:
        print(f"[{src['id']}] failed: {e}", file=sys.stderr)
        return []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)
    out, seen = [], set()
    flt = re.compile(src["filter"], re.I) if src.get("filter") else None
    for it in items:
        if not it["title"] or not it["url"] or it["url"] in seen:
            continue
        if it["date"] and it["date"] < cutoff:
            continue
        if flt and not flt.search(it["title"] + " " + it["summary"]):
            continue
        seen.add(it["url"])
        out.append({
            "source": src["id"], "source_name": src["name"],
            "title": it["title"], "url": it["url"],
            "date": it["date"].astimezone(dt.timezone.utc).strftime("%Y-%m-%d") if it["date"] else None,
            "summary": it["summary"],
        })
    out.sort(key=lambda x: x["date"] or "", reverse=True)
    return out[:PER_SOURCE]

def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "news.json"
    labs = []
    for src in SOURCES:
        items = collect(src)
        print(f"[{src['id']}] {len(items)} items", file=sys.stderr)
        labs.append({"id": src["id"], "name": src["name"], "home": src["home"], "items": items})
    data = {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "labs": labs}
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print(f"wrote {out_path}", file=sys.stderr)

if __name__ == "__main__":
    main()
