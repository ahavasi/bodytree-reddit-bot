"""Post confidence-gated replies queued by the Claude routine (full-auto).

Reads queue/approved.json — items the routine already passed through the
confidence gate. This script re-enforces the hard guardrails (threshold, daily
cap, account age/karma, rate-limit sleeps) as a defence-in-depth backstop, posts
each reply, records it, and archives processed items.

approved.json item shape:
  {
    "id": "<submission id>",
    "subreddit": "bodyweightfitness",
    "permalink": "https://www.reddit.com/...",
    "reply": "<the comment text>",
    "confidence": 0.86
  }

Run:  python3 reddit-bot/post_replies.py
"""
import time

from common import (
    APPROVED_PATH,
    ARCHIVE_PATH,
    get_reddit,
    load_config,
    load_json,
    load_state,
    save_state,
    write_json,
)


def _today():
    return time.strftime("%Y-%m-%d", time.gmtime())


def _account_ok(reddit, scfg):
    me = reddit.user.me()
    age_days = (time.time() - me.created_utc) / 86400
    karma = (me.comment_karma or 0) + (me.link_karma or 0)
    if age_days < scfg["min_account_age_days"]:
        print(f"Account too new ({age_days:.0f}d < {scfg['min_account_age_days']}d); aborting.")
        return False
    if karma < scfg["min_account_karma"]:
        print(f"Account karma too low ({karma} < {scfg['min_account_karma']}); aborting.")
        return False
    return True


def main():
    cfg = load_config()
    scfg = cfg["safety"]
    threshold = scfg["confidence_threshold"]
    daily_cap = scfg["max_replies_per_day"]

    approved = load_json(APPROVED_PATH, [])
    if not approved:
        print("No approved replies queued.")
        return

    state = load_state()
    answered = set(state.get("redditAnsweredPosts", []))
    last_run = state.get("lastRun", {})

    today = _today()
    posted_today = last_run.get("redditRepliesCount", 0) if last_run.get("redditRepliesDate") == today else 0

    reddit = get_reddit()
    if not _account_ok(reddit, scfg):
        return

    archive = load_json(ARCHIVE_PATH, [])
    remaining = []
    posted = 0

    for item in approved:
        if posted_today + posted >= daily_cap:
            remaining.append(item)  # over cap — keep for next run
            continue
        if item["id"] in answered:
            continue  # already answered in a prior run
        if item.get("confidence", 0) < threshold:
            item["skipped"] = "below_confidence"
            archive.append(item)
            continue

        try:
            submission = reddit.submission(id=item["id"])
            if submission.locked or submission.archived:
                item["skipped"] = "locked_or_archived"
                archive.append(item)
                continue
            comment = submission.reply(item["reply"])
        except Exception as e:  # noqa: BLE001 — log and continue, never crash the batch
            item["error"] = str(e)
            remaining.append(item)
            print(f"Error replying to {item['id']}: {e}")
            continue

        answered.add(item["id"])
        item["posted_comment"] = f"https://www.reddit.com{comment.permalink}"
        archive.append(item)
        posted += 1
        print(f"Replied to {item['id']} in r/{item['subreddit']} -> {item['posted_comment']}")
        time.sleep(scfg["sleep_between_actions"])

    # Persist results.
    state["redditAnsweredPosts"] = sorted(answered)
    last_run["redditRepliesDate"] = today
    last_run["redditRepliesCount"] = posted_today + posted
    state["lastRun"] = last_run
    save_state(state)

    write_json(ARCHIVE_PATH, archive)
    write_json(APPROVED_PATH, remaining)
    print(f"Posted {posted} repl(y/ies); {len(remaining)} left queued.")


if __name__ == "__main__":
    main()
