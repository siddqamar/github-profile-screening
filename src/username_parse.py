"""Parse free-form GitHub handles and profile URLs into usernames."""

from __future__ import annotations

import re

# GitHub username rules: 1–39 chars, alphanumeric or hyphens, no leading/trailing hyphen
_GITHUB_USERNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38}$")

# Matches github.com profile URLs (with or without protocol / www)
_GITHUB_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/"
    r"([a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38})",
    re.IGNORECASE,
)

# Reserved first path segments that are not user profiles
_GITHUB_NON_USER_PATHS = frozenset(
    {
        "about",
        "account",
        "blog",
        "collections",
        "contact",
        "customer-stories",
        "enterprise",
        "events",
        "explore",
        "features",
        "gist",
        "issues",
        "join",
        "login",
        "logout",
        "marketplace",
        "new",
        "notifications",
        "organizations",
        "orgs",
        "pricing",
        "pulls",
        "search",
        "security",
        "settings",
        "site",
        "sponsors",
        "stars",
        "topics",
        "trending",
        "users",
        "watchings",
    }
)


def extract_username(raw: str) -> str | None:
    """Extract a GitHub username from free-form input.

    Accepts:
      - bare handles: torvalds
      - @handles: @torvalds
      - full or partial profile URLs:
          https://github.com/torvalds
          http://github.com/torvalds/
          github.com/torvalds
          www.github.com/torvalds/repo
          https://github.com/torvalds?tab=repositories

    Returns:
        Cleaned username, or None if nothing usable could be extracted.
    """
    value = raw.strip()
    if not value:
        return None

    url_match = _GITHUB_URL_RE.search(value)
    if url_match:
        candidate = url_match.group(1)
        if candidate.lower() in _GITHUB_NON_USER_PATHS:
            return None
        return candidate

    value = value.strip("<>\"'()[]{}.,;")

    if value.startswith("@"):
        value = value[1:]

    value = value.split("/")[0].split("?")[0].split("#")[0].strip()

    if not value or not _GITHUB_USERNAME_RE.match(value):
        return None

    return value


def parse_usernames(input_text: str) -> list[str]:
    """Parse usernames from input text.

    Accepts handles with or without @, and GitHub profile URLs.
    Entries that cannot be parsed are skipped.

    Args:
        input_text: Text containing usernames (one per line or comma-separated).

    Returns:
        List of cleaned usernames (deduplicated, order preserved).
    """
    usernames: list[str] = []
    for line in input_text.replace(",", "\n").split("\n"):
        username = extract_username(line)
        if username:
            usernames.append(username)
    return list(dict.fromkeys(usernames))
