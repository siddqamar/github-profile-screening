"""Tests for free-form GitHub handle / URL parsing."""

import pytest
from src.username_parse import extract_username, parse_usernames


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("torvalds", "torvalds"),
        ("@torvalds", "torvalds"),
        ("  @torvalds  ", "torvalds"),
        ("https://github.com/torvalds", "torvalds"),
        ("http://github.com/torvalds/", "torvalds"),
        ("github.com/torvalds", "torvalds"),
        ("www.github.com/torvalds", "torvalds"),
        ("https://www.github.com/torvalds", "torvalds"),
        ("https://github.com/torvalds?tab=repositories", "torvalds"),
        ("https://github.com/torvalds/linux", "torvalds"),
        ("", None),
        ("@@@", None),
        ("not a user!!!", None),
        ("https://github.com/settings", None),
        ("https://gitlab.com/torvalds", None),
        ("-invalid", None),
        ("a", "a"),
    ],
)
def test_extract_username(raw: str, expected: str | None) -> None:
    assert extract_username(raw) == expected


def test_parse_usernames_mixed_formats_and_dedupe() -> None:
    text = """
    torvalds
    @microsoft
    https://github.com/google
    github.com/facebook
    torvalds
    not-valid!!!
    https://github.com/settings
    """
    assert parse_usernames(text) == [
        "torvalds",
        "microsoft",
        "google",
        "facebook",
    ]


def test_parse_usernames_comma_separated() -> None:
    assert parse_usernames("torvalds, @gaearon, github.com/octocat") == [
        "torvalds",
        "gaearon",
        "octocat",
    ]


def test_parse_usernames_empty() -> None:
    assert parse_usernames("") == []
    assert parse_usernames("   \n  ,  ") == []
