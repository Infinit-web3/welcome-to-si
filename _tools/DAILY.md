# Welcome to SI – daily edition (how to run)

Runs every morning. Goal: a new edition of welcome-to.si written from primary sources, pushed to `main`.
Hitrost pulls and deploys automatically through a GitHub webhook (live within ~10 s of the push).

## Steps

0. Make sure you are inside a checkout of `Infinit-web3/welcome-to-si` on branch `main`. If there is no clone
   in the working directory, run `git clone https://github.com/Infinit-web3/welcome-to-si.git && cd welcome-to-si`,
   then `git pull origin main`. All paths below are relative to the repository root.
1. `cd _tools && python3 fetch_news.py news.json` – pulls the latest posts from the labs' own feeds
   (Anthropic page, OpenAI, DeepMind, Google, Meta, Microsoft, NVIDIA, Mistral, Hugging Face).
2. Read `news.json`. Pick the 5–6 most important items from the last 24–48 h. Open each source page
   (curl + strip HTML is fine) and take the facts from the source itself: numbers, dates, names.
3. Write `briefing.json` (same schema as the current file):
   - `date`: today (Europe/Ljubljana).
   - `items`: 5–6 entries. `lab` = who said it; `headline` = plain, specific, no hype; `body` = 3–5 sentences
     of facts with numbers and dates, written from the source, in British English; `sources` = the primary
     links only (lab blog, newsroom, paper). Never cite a rewrite of a rewrite. No "revolutionary", "game-changing".
   - `number`: the number of the day – `value` (short, e.g. "$2.5B", "1M tokens", "70 partners"), `label`
     (one sentence, what the number is), `source` {label, url} (primary). Pick the most concrete figure from
     today's items. Required every day.
   - `scoreboard`: keep it. Update `as_of` and entries only when there is a new primary-source fact about who
     uses "super intelligence (SI)" vs "AI" (a company blog, an earnings call transcript, a government page).
     When an organisation flips, also append to `scoreboard.changes` {date, who, to: "SI" or "AI", note}
     (date = date of the primary source, not today). Never backdate or invent entries.
   - A new day's briefing.json has NO `evening` key (the evening run adds it) – do not carry yesterday's over.
3b. Voices – what people said about it. `python3 fetch_voices.py` (about 10 s, no keys) writes `voices_raw.json`:
   `bluesky` (posts from ~115 named researchers, founders, reporters and orgs, sorted by engagement, with
   `group` research/writer/policy/press/org), `essays` (named newsletters and blogs, last 48 h), `press` (AI desks),
   `hn` (AI stories on the Hacker News front page), `papers` (Hugging Face daily papers by upvotes + arXiv IDs people
   linked to), `reddit` (often empty – Reddit blocks cloud IPs; fine). Pick 5–8 for `briefing.json["voices"]`:
   `{"intro": "...", "items": [{who, role, where, kind, date, quote, note?, url, more?{label,url}}]}`.
   - Never repeat a voice from an earlier edition: candidates carrying a `used` field (the date they ran) are out,
     and so is any URL listed in `_tools/voices_used.json` (render.py maintains it). A person may return on
     another day with a new post; the same post never.
   - Mix them: at least two researchers or lab people, one essay, one reporter; at most one entry per person;
     at most two from the `press` group (outlet accounts post a lot, they are not the point). Prefer posts that say
     something – a claim, a number, a position – over links-only posts and jokes. The HN thread or a paper counts
     when the community clearly cared (hundreds of points / many upvotes).
   - `quote` is VERBATIM from the post or page (open the URL and copy; trim only at sentence boundaries, never
     change the meaning, keep their spelling). Max ~280 characters. For an essay, quote one real sentence from the
     text, not the headline. `note` is our context, one or two sentences, plain, optional. `kind` ∈ post, essay,
     paper, thread, talk, report. `where` is the platform or outlet (Bluesky, Substack, Hacker News, arXiv…).
     `date` is the post's date. Never invent a quote; if you cannot open the source, drop it.
   - The first item should be a short, strong quote (≤ 220 chars): it becomes the day's quote card on IG/FB.
   - A GitHub Action (`.github/workflows/voices.yml`) runs the same script at 04:30 and 16:30 and commits
     `_tools/voices_raw.json`, so after `git pull` a fresh file is normally already there. If this environment
     cannot reach the sources, `fetch_voices.py` prints "NETWORK BLOCKED here" and keeps that file – use it.
     Essays, top Hacker News articles and linked articles carry an `excerpt` (the first ~1500 characters of the
     page, verbatim): quote from the excerpt or the post text when you cannot open the page yourself. Never
     paraphrase inside quotation marks.
   - If `voices_raw.json` is older than 24 h (`generated`) or holds fewer than 10 candidates in `bluesky` +
     `essays` + `hn` together, leave `voices` out of briefing.json entirely: the page and the social run then
     simply skip the section and the quote card. Say so in the report.
4. `python3 render.py` – writes `index.html`, `editions/YYYY-MM-DD/index.html` (permanent archive copy),
   `editions/index.html`, `about.html`, `news.json`, `sitemap.xml` to the repo root and updates
   `_tools/editions.json`. Never delete anything under `editions/`.
5. `python3 social_render.py` – writes `social/YYYY-MM-DD/*.png` (feed card, 3 story cards, wide card, the Voices
   quote card `voices.png`), `social/latest.json` (texts per platform) and `feed.xml`. Pillow only; no browser needed.
6. Quick check: `index.html` contains today's date in the stamp, no empty lab blocks, no placeholder text, a
   `<section id="voices">` with 5–8 figures; `social/latest.json` has today's date and an `images.voices` entry.
7. Commit and push to `main` from the repository root:
   `cd .. && git add -A && git -c user.name="Welcome to SI bot" -c user.email="hello@made-with.si" commit -m "Edition YYYY-MM-DD" && git push origin main`.
8. Verify: `curl -s https://welcome-to.si/ | grep -o 'class="stamp">[^<]*'` shows today's date. If it does not
   within 60 s, report it; do not retry the push.
9. Publish to social (Facebook Page + Instagram feed + 3 stories + the Voices quote card as a second post on
   both) – only after step 8 passed, because Meta fetches the images from welcome-to.si:
   `cd _tools && python3 social_post.py`. It reads the credentials from
   the environment variables `META_PAGE_TOKEN`, `META_PAGE_ID`, `IG_USER_ID` (never print or commit them) and
   records what went out in `_tools/posted.json`, so a re-run never double-posts. If it reports a failure,
   run it once more after 60 s; if it still fails, report the error text and move on.
10. Commit `_tools/posted.json` (and `_tools/editions.json` if changed):
    `cd .. && git add -A && git -c user.name="Welcome to SI bot" -c user.email="hello@made-with.si" commit -m "Posted YYYY-MM-DD" && git push origin main`.

## Rules

- Never describe Infinit d.o.o. as "small".
- Primary sources only. If a story has no primary source, leave it out.
- Keep the page in English. Keep the layout; only the data files change.
- Do not touch `og.png`, `robots.txt`, `.htaccess`.
- Social texts and cards come from `briefing.json` automatically; do not hand-write posts. Never put the
  token or any credential in a file, a commit message or the report.
- Voices are quotes, not endorsements: pick for relevance and substance, across the spectrum (builders, critics,
  policy, reporters). No X/Twitter: its API is pay-per-post and we do not scrape it.
- There is a second run at 18:06 (see `EVENING.md`); the morning run never touches `evening`.
