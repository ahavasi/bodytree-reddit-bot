"""Scan target subreddits for on-topic, unanswered threads.

Mechanical only — no judgement. Writes candidates to queue/candidates.json for
the Claude routine to draft replies against. Run:  python3 reddit-bot/find_threads.py
"""
import time

from common import (
    CANDIDATES_PATH,
    get_reddit,
    load_config,
    load_state,
    write_json,
)


def _matches_keywords(submission, keywords):
    haystack = f"{submission.title}\n{submission.selftext or ''}".lower()
    return any(kw in haystack for kw in keywords)


def main():
    cfg = load_config()
    rcfg, fcfg = cfg["reddit"], cfg["filter"]
    keywords = [k.lower() for k in fcfg["keywords"]]

    state = load_state()
    answered = set(state.get("redditAnsweredPosts", []))

    reddit = get_reddit()
    now = time.time()
    max_age = fcfg["max_age_hours"] * 3600

    seen = set()
    candidates = []
    for sub_name in rcfg["target_subreddits"]:
        subreddit = reddit.subreddit(sub_name)
        for listing in rcfg["listings"]:
            for s in getattr(subreddit, listing)(limit=rcfg["scan_limit"]):
                if s.id in seen or s.id in answered:
                    continue
                if s.stickied or getattr(s, "locked", False):
                    continue
                if (now - s.created_utc) > max_age:
                    continue
                if s.score < fcfg["min_score"]:
                    continue
                if s.num_comments > fcfg["max_existing_comments"]:
                    continue
                if not _matches_keywords(s, keywords):
                    continue
                seen.add(s.id)
                candidates.append(
                    {
                        "id": s.id,
                        "subreddit": sub_name,
                        "title": s.title,
                        "selftext": (s.selftext or "")[:4000],
                        "permalink": f"https://www.reddit.com{s.permalink}",
                        "url": s.url,
                        "score": s.score,
                        "num_comments": s.num_comments,
                        "created_utc": s.created_utc,
                    }
                )

    write_json(CANDIDATES_PATH, candidates)
    print(f"Wrote {len(candidates)} candidate(s) to {CANDIDATES_PATH}")


if __name__ == "__main__":
    main()
