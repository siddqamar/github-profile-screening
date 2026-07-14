"""GitHub API client module for profile and repository data fetching."""

import time
from typing import Any

import requests


class GitHubAPIClient:
    """Client for interacting with GitHub REST API."""

    BASE_URL = "https://api.github.com"
    RATE_LIMIT_BUFFER = 0.5

    def __init__(self, token: str | None = None):
        """Initialize the GitHub API client.

        Args:
            token: GitHub Personal Access Token for authenticated requests.
        """
        self.token = token
        self.session = requests.Session()
        self.session.headers.update(
            {"Accept": "application/vnd.github.v3+json", "User-Agent": "GitHub-Profile-Reviewer"}
        )
        if token:
            self.session.headers["Authorization"] = f"token {token}"

    def _make_request(self, endpoint: str, params: dict | None = None) -> dict | list | None:
        """Make a request to the GitHub API with rate limiting handling.

        Args:
            endpoint: API endpoint path (e.g., '/users/username').
            params: Query parameters for the request.

        Returns:
            JSON response data or None if rate limited.
        """
        url = f"{self.BASE_URL}{endpoint}"
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.session.get(url, params=params)
                remaining = int(response.headers.get("X-RateLimit-Remaining", 0))
                reset_time = int(response.headers.get("X-RateLimit-Reset", 0))

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 403 and remaining == 0:
                    wait_time = max(reset_time - time.time(), 0) + 1
                    if wait_time > 0:
                        time.sleep(wait_time)
                        continue
                    return None
                elif response.status_code == 404:
                    return None
                elif response.status_code >= 500:
                    time.sleep(2)
                    continue
                else:
                    try:
                        response.raise_for_status()
                    except requests.exceptions.HTTPError:
                        return None
                    return None
            except requests.exceptions.RequestException:
                if attempt < max_retries - 1:
                    time.sleep(1)
                    continue
                return None
        return None

    def get_user(self, username: str) -> dict | list | None:
        """Fetch GitHub user profile data.

        Args:
            username: GitHub username to fetch.

        Returns:
            User profile data or None if not found.
        """
        return self._make_request(f"/users/{username}")

    def get_user_repos(
        self, username: str, per_page: int = 100, sort: str = "updated"
    ) -> list[dict]:
        """Fetch repositories for a GitHub user.

        Args:
            username: GitHub username.
            per_page: Number of repos per page (max 100).
            sort: Sort order for repos ('updated', 'created', 'pushed', 'full_name').

        Returns:
            List of repository data dictionaries.
        """
        repos = []
        page = 1
        while len(repos) < per_page:
            params = {"per_page": min(100, per_page - len(repos)), "page": page, "sort": sort}
            response = self._make_request(f"/users/{username}/repos", params)
            if not response:
                break
            repos.extend(response)
            if len(response) < 100:
                break
            page += 1
        return repos

    def get_rate_limit_status(self) -> dict:
        """Get current rate limit status.

        Returns:
            Dictionary with rate limit information.
        """
        response = self.session.get(f"{self.BASE_URL}/rate_limit")
        if response.status_code == 200:
            data = response.json()
            return {
                "remaining": data["resources"]["core"]["remaining"],
                "limit": data["resources"]["core"]["limit"],
                "reset": data["resources"]["core"]["reset"],
            }
        return {"remaining": 0, "limit": 0, "reset": 0}


def fetch_user_profile(client: GitHubAPIClient, username: str) -> dict[str, Any]:
    """Fetch complete profile data for a GitHub user.

    Args:
        client: GitHub API client instance.
        username: GitHub username to fetch.

    Returns:
        Dictionary with aggregated profile data.
    """
    user_data = client.get_user(username)
    if not user_data or not isinstance(user_data, dict):
        return {"username": username, "error": "Profile not found or private"}

    repos = client.get_user_repos(username)

    result = {
        "username": username,
        "name": user_data.get("name") or "",
        "bio": user_data.get("bio") or "",
        "company": user_data.get("company") or "",
        "location": user_data.get("location") or "",
        "blog": user_data.get("blog") or "",
        "twitter": user_data.get("twitter_username") or "",
        "public_repos": user_data.get("public_repos") or 0,
        "followers": user_data.get("followers") or 0,
        "following": user_data.get("following") or 0,
        "created_at": user_data.get("created_at") or "",
        "avatar_url": user_data.get("avatar_url") or "",
        "profile_url": user_data.get("html_url") or "",
    }

    if repos:
        result.update(analyze_repos(repos))
    else:
        result.update(
            {
                "total_stars": 0,
                "total_forks": 0,
                "repo_count": 0,
                "languages": [],
                "top_repos": [],
                "has_repos": False,
            }
        )

    return result


def analyze_repos(repos: list[dict]) -> dict[str, Any]:
    """Analyze repository data to extract insights.

    Args:
        repos: List of repository data from GitHub API.

    Returns:
        Dictionary with analyzed repository data.
    """
    total_stars = sum((repo.get("stargazers_count") or 0) for repo in repos)
    total_forks = sum((repo.get("forks_count") or 0) for repo in repos)

    languages: dict[str, int] = {}
    for repo in repos:
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1

    sorted_repos = sorted(
        repos, key=lambda r: (r.get("stargazers_count", 0), r.get("forks_count", 0)), reverse=True
    )

    top_repos = []
    for repo in sorted_repos[:5]:
        top_repos.append(
            {
                "name": repo.get("name", ""),
                "description": repo.get("description", ""),
                "stars": repo.get("stargazers_count", 0),
                "forks": repo.get("forks_count", 0),
                "language": repo.get("language", ""),
                "url": repo.get("html_url", ""),
                "topics": repo.get("topics", []),
                "updated_at": repo.get("updated_at", ""),
            }
        )

    return {
        "total_stars": total_stars,
        "total_forks": total_forks,
        "repo_count": len(repos),
        "languages": list(languages.keys()),
        "language_counts": languages,
        "top_repos": top_repos,
        "has_repos": True,
    }


def calculate_profile_score(profile: dict) -> float:
    """Calculate a scoring metric for profile quality.

    Args:
        profile: Profile data dictionary.

    Returns:
        Numeric score for the profile.
    """
    if not profile.get("has_repos", False):
        return 0.0

    stars_weight = 0.4
    forks_weight = 0.2
    repos_weight = 0.2
    followers_weight = 0.2

    max_stars = 1000
    max_forks = 500
    max_repos = 50
    max_followers = 500

    stars_score = min(profile.get("total_stars", 0) / max_stars, 1.0) * stars_weight
    forks_score = min(profile.get("total_forks", 0) / max_forks, 1.0) * forks_weight
    repos_score = min(profile.get("repo_count", 0) / max_repos, 1.0) * repos_weight
    followers_score = min(profile.get("followers", 0) / max_followers, 1.0) * followers_weight

    return round((stars_score + forks_score + repos_score + followers_score) * 100, 2)
