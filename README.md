# bodytree-reddit-bot

A small, rate-limited assistant for the calisthenics / bodyweight-fitness
community. Public mirror of the `reddit-bot/` engine for Reddit Data API
review.

## What it does
1. **Helpful replies** — scans new/rising posts in fitness subreddits for
   unanswered calisthenics technique questions and posts accurate, specific
   training answers. Only replies when it can genuinely help; ≤3 replies/day,
   single OAuth client, well under 100 QPM.
2. **Article posting** — submits long-form how-to guides to our own subreddit
   on a weekly cadence.

The operating account is disclosed in its profile as automated and affiliated
with BodyTree. The bot respects each subreddit's rules, never DMs, never
mass-posts, links external content only when directly relevant to the question,
and never collects Reddit data for AI/ML training.

## How it's built
- `find_threads.py` — scan + filter candidate threads → `queue/candidates.json`
- `post_article.py` — rotate articles → own subreddit (self-throttles)
- `post_replies.py` — post confidence-gated replies; enforces daily cap,
  account age/karma floor, and rate-limit sleeps as defence-in-depth
- `common.py` — shared config / PRAW client / state / `.env` helpers
- `config.yaml` — all product specifics (subs, keywords, thresholds, cadence);
  scripts stay generic
- `ROUTINE.md` — the orchestrator: an assistant drafts the replies + scores
  confidence; these scripts do the mechanical Reddit read/write

## Setup
```bash
pip install -r requirements.txt
cp .env.example .env   # fill in Reddit "script" app credentials
python3 find_threads.py
```

> Note: `post_article.py` reads an article index that lives in the main BodyTree
> site repo (`public/exercises/_index.json`); this mirror is for code review.
