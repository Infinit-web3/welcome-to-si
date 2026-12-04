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
4. `python3 render.py` – writes `index.html`, `editions/YYYY-MM-DD/index.html` (permanent archive copy),
   `editions/index.html`, `about.html`, `news.json`, `sitemap.xml` to the repo root and updates
   `_tools/editions.json`. Never delete anything under `editions/`.
5. `python3 social_render.py` – writes `social/YYYY-MM-DD/*.png` (feed card, 3 story cards, wide card),
   `social/latest.json` (texts per platform) and `feed.xml`. Pillow only; no browser needed.
6. Quick check: `index.html` contains today's date in the stamp, no empty lab blocks, no placeholder text;
   `social/latest.json` has today's date.
7. Commit and push to `main` from the repository root:
   `cd .. && git add -A && git -c user.name="Welcome to SI bot" -c user.email="hello@made-with.si" commit -m "Edition YYYY-MM-DD" && git push origin main`.
8. Verify: `curl -s https://welcome-to.si/ | grep -o 'class="stamp">[^<]*'` shows today's date. If it does not
   within 60 s, report it; do not retry the push.
9. Publish to social (Facebook Page + Instagram feed + 3 stories) – only after step 8 passed, because Meta
   fetches the images from welcome-to.si: `cd _tools && python3 social_post.py`. It reads the credentials from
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
