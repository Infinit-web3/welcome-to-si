# Welcome to SI – evening update (how to run)

Runs at 18:06 Europe/Ljubljana. Goal: add what the labs published since the morning edition to TODAY's edition
(same page, same permalink), refresh Voices if something clearly bigger came up, push, and post one Instagram story.
If nothing new happened, do nothing and say so. Short run; do not rewrite the morning items.

## Steps

0. Checkout of `Infinit-web3/welcome-to-si`, branch `main`, `git pull origin main`. Work in `_tools/`.
   Read `briefing.json`. Its `date` must be today (Europe/Ljubljana). If it is not today (the morning run failed),
   STOP and report "morning edition missing" – do not build a whole edition in the evening.
1. `python3 fetch_news.py news.json` and `python3 fetch_voices.py --hours 12`. If the latter prints
   "NETWORK BLOCKED here", it keeps the `voices_raw.json` that the 16:30 GitHub Action committed (36 h window):
   only entries whose `when` is after this morning's edition count as new for the evening.
2. From `news.json`, find primary-source posts published TODAY that are not already in `briefing.json["items"]`
   (compare URLs and subjects). Open each candidate and judge: is it news from a lab (a model, a paper, a policy,
   a number) or filler (an event recap, a hiring post, a customer story)? Keep 1–3 real ones. If there is nothing
   worth adding, write nothing, post nothing, and report "no evening update" – that is a fine outcome.
3. If there are items: set `briefing.json["evening"] = {"time": "18:05" (the actual time, HH:MM CET), "items": [...]}`
   with the same item schema as the morning (`lab`, `headline`, `body` of 2–4 factual sentences written from the
   source, `sources` primary only). Do not change `items`, `number`, `scoreboard` or `date`. Do not touch
   `voices` unless a single new voice is clearly the story of the day (then replace at most one entry and keep
   the first entry unchanged, because it is already on the morning quote card).
4. `python3 render.py` then `python3 social_render.py` (adds `social/YYYY-MM-DD/story-evening.png` and
   `images.evening_story` in `social/latest.json`; the morning cards are regenerated identically).
5. Check `index.html` contains `id="evening"` and the new headlines, and that the stamp still shows today's date.
6. Commit and push from the repo root:
   `cd .. && git add -A && git -c user.name="Welcome to SI bot" -c user.email="hello@made-with.si" commit -m "Evening update YYYY-MM-DD" && git push origin main`
7. Verify `curl -s https://welcome-to.si/ | grep -c 'id="evening"'` returns 1 within 60 s.
8. `cd _tools && python3 social_post.py --evening` – posts only the evening story to Instagram (credentials from
   the environment variables `META_PAGE_TOKEN`, `META_PAGE_ID`, `IG_USER_ID`; never print them). On failure retry
   once after 60 s, then report the error text.
9. Commit `_tools/posted.json`:
   `cd .. && git add -A && git -c user.name="Welcome to SI bot" -c user.email="hello@made-with.si" commit -m "Posted evening YYYY-MM-DD" && git push origin main`

## Rules

Same as DAILY.md: primary sources only, British English, no hype words, never describe Infinit d.o.o. as "small",
never put a credential anywhere. The evening update is additive: nothing from the morning is removed or reworded.
Report in three lines: what was added (or "no evening update"), the live check, the story id.
