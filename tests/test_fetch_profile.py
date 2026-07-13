"""Tests for profile fetch aggregation (mocked GitHub client)."""

from unittest.mock import MagicMock

from src.github_client import fetch_user_profile


def test_fetch_user_profile_not_found() -> None:
    client = MagicMock()
    client.get_user.return_value = None
    result = fetch_user_profile(client, "missing-user")
    assert result == {
        "username": "missing-user",
        "error": "Profile not found or private",
    }
    client.get_user_repos.assert_not_called()


def test_fetch_user_profile_happy_path() -> None:
    client = MagicMock()
    client.get_user.return_value = {
        "name": "Linus Torvalds",
        "bio": "kernel",
        "company": None,
        "location": "Portland",
        "blog": "",
        "twitter_username": None,
        "public_repos": 2,
        "followers": 100,
        "following": 0,
        "created_at": "2005-01-01T00:00:00Z",
        "avatar_url": "https://example.com/a.png",
        "html_url": "https://github.com/torvalds",
    }
    client.get_user_repos.return_value = [
        {
            "name": "linux",
            "description": "kernel",
            "stargazers_count": 1000,
            "forks_count": 100,
            "language": "C",
            "html_url": "https://github.com/torvalds/linux",
            "topics": [],
            "updated_at": "2024-01-01",
        }
    ]
    result = fetch_user_profile(client, "torvalds")
    assert result["username"] == "torvalds"
    assert result["name"] == "Linus Torvalds"
    assert result["location"] == "Portland"
    assert result["followers"] == 100
    assert result["total_stars"] == 1000
    assert result["has_repos"] is True
    assert "C" in result["languages"]
    assert "error" not in result


def test_fetch_user_profile_no_repos() -> None:
    client = MagicMock()
    client.get_user.return_value = {
        "name": "New User",
        "bio": None,
        "company": None,
        "location": None,
        "blog": None,
        "twitter_username": None,
        "public_repos": 0,
        "followers": 0,
        "following": 0,
        "created_at": "2024-01-01T00:00:00Z",
        "avatar_url": "",
        "html_url": "https://github.com/newbie",
    }
    client.get_user_repos.return_value = []
    result = fetch_user_profile(client, "newbie")
    assert result["has_repos"] is False
    assert result["total_stars"] == 0
    assert result["languages"] == []
