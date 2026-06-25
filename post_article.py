"""Post the next article to OUR OWN subreddit (full-auto, no approval).

Rotates through the product's article index, least-recently-posted first, and
respects a minimum gap between posts. Run:  python3 reddit-bot/post_article.py
"""
import time

from common import (
    REPO_ROOT,
    get_reddit,
    load_config,
    load_json,
    load_state,
    save_state,
)


def _pick_article(articles, posted):
    """Pick the article posted longest ago (or never)."""
    order = {slug: i for i, slug in enumerate(posted)}  # earlier index = older
    # Never-posted first (rank -1), then by how long ago we last posted them.
    return min(articles, key=lambda a: order.get(a["slug"], -1))


def main():
    cfg = load_config()
    pcfg, acfg = cfg["product"], cfg["article_posting"]

    index_path = REPO_ROOT / pcfg["content_index"]
    articles = load_json(index_path, [])
    if not articles:
        print(f"No articles in {index_path}; nothing to post.")
        return

    state = load_state()
    posted = state.get("postedArticles", [])
    last_run = state.get("lastRun", {})

    last = last_run.get("redditArticle")
    if last and (time.time() - last) < acfg["min_days_between_posts"] * 86400:
        days = acfg["min_days_between_posts"]
        print(f"Skipped: last article posted < {days}d ago.")
        return

    article = _pick_article(articles, posted)
    url = pcfg["article_url"].format(slug=article["slug"])

    reddit = get_reddit()
    submission = reddit.subreddit(cfg["reddit"]["own_subreddit"]).submit(
        title=article["title"], url=url
    )
    print(f"Posted '{article['title']}' -> {submission.shortlink}")

    # Move this slug to the end of the rotation (most recently posted).
    posted = [s for s in posted if s != article["slug"]] + [article["slug"]]
    state["postedArticles"] = posted
    last_run["redditArticle"] = time.time()
    state["lastRun"] = last_run
    save_state(state)


if __name__ == "__main__":
    main()
