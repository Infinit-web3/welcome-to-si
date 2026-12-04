"""Publish today's edition to Facebook Page + Instagram (feed + stories) via the Meta Graph API.

Reads social/latest.json (written by social_render.py) and _tools/posted.json (what is already out),
so re-running never double-posts. Credentials come from environment variables only:

  META_PAGE_TOKEN   system-user / page token with pages_manage_posts, instagram_basic, instagram_content_publish
  META_PAGE_ID      Facebook Page ID
  IG_USER_ID        Instagram professional account ID connected to the page

Usage:
  python3 social_post.py            publish whatever is not yet posted for today's edition
                                    (feed card to FB + IG, 3 IG stories, the Voices quote card to FB + IG,
                                     and the evening story if the evening run added items)
  python3 social_post.py --evening  only the evening story (used by the 18:00 run)
  python3 social_post.py --dry-run  print what would be posted, call nothing
  python3 social_post.py --check    verify token + IDs and exit

Images must be publicly reachable (Meta fetches them), so run this only after the site deploy is live;
the script waits up to ~3 minutes for the image URLs to return 200.
"""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
GRAPH = "https://graph.facebook.com"
POSTED = os.path.join(HERE, "posted.json")

TOKEN = os.environ.get("META_PAGE_TOKEN", "").strip()
PAGE_ID = os.environ.get("META_PAGE_ID", "").strip()
IG_ID = os.environ.get("IG_USER_ID", "").strip()
DRY = "--dry-run" in sys.argv
CHECK = "--check" in sys.argv


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def graph(method, path, _token=None, **params):
    params["access_token"] = _token or TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{GRAPH}/{path}"
    if method == "GET":
        url += "?" + data.decode()
        req = urllib.request.Request(url)
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        try:
            err = json.loads(body).get("error", {})
            raise RuntimeError(f"Graph {e.code}: {err.get('message')} (code {err.get('code')}, sub {err.get('error_subcode')})")
        except json.JSONDecodeError:
            raise RuntimeError(f"Graph {e.code}: {body[:300]}")


def wait_live(urls, timeout=180):
    deadline = time.time() + timeout
    pending = list(urls)
    while pending and time.time() < deadline:
        still = []
        for u in pending:
            try:
                req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "welcome-to-si-bot"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status != 200:
                        still.append(u)
            except Exception:
                still.append(u)
        pending = still
        if pending:
            time.sleep(10)
    return pending  # empty = all live


def ig_publish(ig_id, **media_params):
    """Create a container, wait until FINISHED, publish. Returns media id."""
    c = graph("POST", f"{ig_id}/media", **media_params)
    cid = c["id"]
    for _ in range(30):
        st = graph("GET", cid, fields="status_code,status")
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"IG container error: {st}")
        time.sleep(5)
    pub = graph("POST", f"{ig_id}/media_publish", creation_id=cid)
    return pub["id"]


def main():
    missing = [k for k, v in (("META_PAGE_TOKEN", TOKEN), ("META_PAGE_ID", PAGE_ID), ("IG_USER_ID", IG_ID)) if not v]
    if missing and not DRY:
        log("missing env:", ", ".join(missing), "- nothing posted (set them in the environment variables)")
        return 2

    if CHECK:
        me = graph("GET", PAGE_ID, fields="name,instagram_business_account")
        log("page:", me.get("name"), "| ig:", me.get("instagram_business_account", {}).get("id"))
        ig = graph("GET", IG_ID, fields="username,media_count")
        log("instagram:", ig)
        return 0

    latest = json.load(open(os.path.join(SITE, "social", "latest.json"), encoding="utf-8"))
    date = latest["date"]
    posted = json.load(open(POSTED, encoding="utf-8")) if os.path.exists(POSTED) else {}
    today = posted.setdefault(date, {})
    texts, images = latest["texts"], latest["images"]

    only_evening = "--evening" in sys.argv
    plan = []
    if not only_evening:
        if "facebook" not in today:
            plan.append(("facebook", images["feed"], texts["facebook"]))
        if "instagram" not in today:
            plan.append(("instagram", images["feed"], texts["instagram"]))
        done_stories = set(today.get("stories", {}).keys())
        for i, u in enumerate(images.get("stories", []), 1):
            if str(i) not in done_stories:
                plan.append((f"story-{i}", u, ""))
        # second feed post: the day's quote card ("Voices")
        if images.get("voices") and texts.get("voices_facebook") and "voices_facebook" not in today:
            plan.append(("voices_facebook", images["voices"], texts["voices_facebook"]))
        if images.get("voices") and texts.get("voices_instagram") and "voices_instagram" not in today:
            plan.append(("voices_instagram", images["voices"], texts["voices_instagram"]))
    # evening update: one story (only exists when the evening run added items)
    if images.get("evening_story") and "evening_story" not in today:
        plan.append(("evening_story", images["evening_story"], ""))
    if not plan:
        log("nothing to do: edition", date, "already fully posted")
        return 0

    if DRY:
        for kind, img, txt in plan:
            log(f"[dry-run] {kind}: {img}\n{txt}\n")
        return 0

    pending = wait_live({img for _, img, _ in plan})
    if pending:
        log("images not live yet, aborting:", pending)
        return 3

    # Posting as the Page needs a *Page* access token, not the system-user token itself
    # (otherwise Graph answers "(#200) publish_actions ... deprecated").
    page_token = None
    if any(k in ("facebook", "voices_facebook") for k, _, _ in plan):
        try:
            page_token = graph("GET", PAGE_ID, fields="access_token")["access_token"]
        except Exception as e:
            log("could not get Page access token:", e)

    rc = 0
    for kind, img, txt in plan:
        try:
            if kind in ("facebook", "voices_facebook"):
                if not page_token:
                    raise RuntimeError("no Page access token (system user needs pages_manage_posts on this Page)")
                r = graph("POST", f"{PAGE_ID}/photos", _token=page_token, url=img, message=txt, published="true")
                today[kind] = r.get("post_id") or r.get("id")
                log(kind, "ok", today[kind])
            elif kind in ("instagram", "voices_instagram"):
                today[kind] = ig_publish(IG_ID, image_url=img, caption=txt)
                log(kind, "ok", today[kind])
                time.sleep(3)
            elif kind == "evening_story":
                today["evening_story"] = ig_publish(IG_ID, image_url=img, media_type="STORIES")
                log("evening story ok", today["evening_story"])
            else:
                n = kind.split("-")[1]
                mid = ig_publish(IG_ID, image_url=img, media_type="STORIES")
                today.setdefault("stories", {})[n] = mid
                log("instagram story", n, "ok", mid)
                time.sleep(3)
        except Exception as e:
            rc = 1
            log(kind, "FAILED:", e)
        finally:
            with open(POSTED, "w", encoding="utf-8") as fh:
                json.dump(posted, fh, indent=1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
