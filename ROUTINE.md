# Reddit Growth Routine (orchestrator)

This is the prompt a scheduled Claude Code agent runs (register it with `/schedule`).
It does the *thinking* — finding good threads, drafting genuinely helpful replies,
and gating on quality. The Python scripts in this dir do the mechanical Reddit
read/write. Full-auto: no human approval step.

> Tracked here (not in `.claude/`, which is gitignored) so the routine is
> version-controlled. The cloud routine references these instructions.

## Credentials
Reddit OAuth ("script" app) creds must be present, either in `reddit-bot/.env`
(local) or injected as routine secrets (cloud): `REDDIT_CLIENT_ID`,
`REDDIT_CLIENT_SECRET`, `REDDIT_USERNAME`, `REDDIT_PASSWORD`, `REDDIT_USER_AGENT`.

## Each run, do this in order

1. **Find threads.** Run `python3 reddit-bot/find_threads.py`. Read
   `reddit-bot/queue/candidates.json`.

2. **Draft a reply for each candidate.** For each thread, write an answer to the
   *actual question asked*, grounded in the `knowledge_base` from `config.yaml`
   (Overcoming Gravity programming concepts — **paraphrase only, never quote the
   book**). Constraints:
   - Match the brand voice in `PRODUCT.md`: Disciplined · Earned · Calm. No hype,
     no marketing voice, no emoji spam.
   - Lead with genuine help. Only include a `bodytree.app/exercises/<slug>` link
     when the thread is *directly* on-topic for a specific article (see
     `public/exercises/_index.json`); otherwise no link at all.
   - Be specific and correct. If you can't add real value, don't draft one.

3. **Confidence gate.** Self-score each draft 0–1 on: does it directly answer the
   question, is it accurate, is it genuinely useful, is it appropriately humble
   about the source. Keep only drafts `>= safety.confidence_threshold` in
   `config.yaml`. Write the kept drafts to `reddit-bot/queue/approved.json` as:
   ```json
   [{ "id": "<submission id>", "subreddit": "<sub>",
      "permalink": "<url>", "reply": "<text>", "confidence": 0.86 }]
   ```

4. **Post replies.** Run `python3 reddit-bot/post_replies.py`. It re-enforces the
   threshold, the daily cap, account age/karma minimums, and rate-limit sleeps,
   then records posted threads in `_routine-state.json.redditAnsweredPosts`.

5. **Article post (weekly cadence).** Run `python3 reddit-bot/post_article.py`.
   It self-skips if it posted within `article_posting.min_days_between_posts`, so
   it's safe to call every run.

6. **Summarize.** Report what was scanned, drafted, gated out, posted, and
   skipped. (Visibility only — not an approval gate.)

## Tuning
- Start with ONE target sub and a tiny `max_replies_per_day`; widen only after
  replies are well received.
- Everything product-specific (subs, keywords, thresholds, cadence) lives in
  `config.yaml` — never hardcode it here.
