"""Shared helpers for the Reddit growth bot scripts.

Product-agnostic: everything specific to a brand lives in config.yaml and the
.env credentials. find_threads.py / post_article.py / post_replies.py import
from here so the engine can be reused by another product with its own config.
"""
import json
import os
import sys
from pathlib import Path

import yaml

# reddit-bot/ dir, and the repo root one level up (config paths are repo-relative).
BOT_DIR = Path(__file__).resolve().parent
REPO_ROOT = BOT_DIR.parent
QUEUE_DIR = BOT_DIR / "queue"
STATE_PATH = REPO_ROOT / "_routine-state.json"

CANDIDATES_PATH = QUEUE_DIR / "candidates.json"
APPROVED_PATH = QUEUE_DIR / "approved.json"
ARCHIVE_PATH = QUEUE_DIR / "archive.json"


def load_config():
    """Load config.yaml (override with REDDIT_BOT_CONFIG=path)."""
    path = Path(os.environ.get("REDDIT_BOT_CONFIG", BOT_DIR / "config.yaml"))
    with open(path) as f:
        return yaml.safe_load(f)


def _load_dotenv():
    """Minimal .env loader so the scripts run without extra deps. Does not
    overwrite vars already set in the environment (e.g. cloud-routine secrets)."""
    env_path = BOT_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_reddit():
    """Authenticated PRAW client from environment / .env credentials."""
    import praw

    _load_dotenv()
    required = [
        "REDDIT_CLIENT_ID",
        "REDDIT_CLIENT_SECRET",
        "REDDIT_USERNAME",
        "REDDIT_PASSWORD",
        "REDDIT_USER_AGENT",
    ]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        sys.exit(f"Missing Reddit credentials: {', '.join(missing)} (see reddit-bot/.env)")

    return praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        username=os.environ["REDDIT_USERNAME"],
        password=os.environ["REDDIT_PASSWORD"],
        user_agent=os.environ["REDDIT_USER_AGENT"],
    )


def load_state():
    if not STATE_PATH.exists():
        return {}
    with open(STATE_PATH) as f:
        return json.load(f)


def save_state(state):
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def load_json(path, default):
    if not Path(path).exists():
        return default
    with open(path) as f:
        return json.load(f)


def write_json(path, data):
    QUEUE_DIR.mkdir(exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
