"""Tests for repo analysis and profile scoring."""

from src.display import display_value
from src.github_client import analyze_repos, calculate_profile_score


def test_calculate_score_no_repos() -> None:
    assert calculate_profile_score({"has_repos": False}) == 0.0
    assert calculate_profile_score({}) == 0.0


def test_calculate_score_caps_at_100() -> None:
    profile = {
        "has_repos": True,
        "total_stars": 10_000,
        "total_forks": 10_000,
        "repo_count": 500,
        "followers": 10_000,
    }
    assert calculate_profile_score(profile) == 100.0


def test_calculate_score_partial() -> None:
    profile = {
        "has_repos": True,
        "total_stars": 500,  # 0.5 * 0.4 = 0.2
        "total_forks": 0,
        "repo_count": 0,
        "followers": 0,
    }
    assert calculate_profile_score(profile) == 20.0


def test_analyze_repos_aggregates() -> None:
    repos = [
        {
            "name": "hot",
            "description": "popular",
            "stargazers_count": 100,
            "forks_count": 10,
            "language": "Python",
            "html_url": "https://github.com/u/hot",
            "topics": ["ml"],
            "updated_at": "2024-01-01",
        },
        {
            "name": "cold",
            "description": None,
            "stargazers_count": 1,
            "forks_count": 0,
            "language": "Python",
            "html_url": "https://github.com/u/cold",
            "topics": [],
            "updated_at": "2024-01-02",
        },
        {
            "name": "js",
            "description": "",
            "stargazers_count": 50,
            "forks_count": 5,
            "language": "JavaScript",
            "html_url": "https://github.com/u/js",
            "topics": [],
            "updated_at": "2024-01-03",
        },
    ]
    result = analyze_repos(repos)
    assert result["total_stars"] == 151
    assert result["total_forks"] == 15
    assert result["repo_count"] == 3
    assert result["has_repos"] is True
    assert set(result["languages"]) == {"Python", "JavaScript"}
    assert result["language_counts"]["Python"] == 2
    assert result["top_repos"][0]["name"] == "hot"
    assert result["top_repos"][0]["stars"] == 100


def test_display_value_na() -> None:
    assert display_value(None) == "N/A"
    assert display_value("") == "N/A"
    assert display_value("   ") == "N/A"
    assert display_value([]) == "N/A"
    assert display_value("alice") == "alice"
    assert display_value(0) == 0
