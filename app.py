"""Streamlit application for GitHub Profile Reviewer."""

import re
import time
from io import StringIO
from typing import Any

import pandas as pd
import streamlit as st

from src.github_client import (
    GitHubAPIClient,
    calculate_profile_score,
    fetch_user_profile,
)

st.set_page_config(
    page_title="GitHub Profile Reviewer",
    page_icon="github",
    layout="wide",
    initial_sidebar_state="expanded",
)

# GitHub username rules: 1–39 chars, alphanumeric or hyphens, no leading/trailing hyphen
_GITHUB_USERNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38}$")

# Matches github.com profile URLs (with or without protocol / www)
_GITHUB_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/([a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38})",
    re.IGNORECASE,
)

# Reserved first path segments that are not user profiles
_GITHUB_NON_USER_PATHS = frozenset({
    "about", "account", "blog", "collections", "contact", "customer-stories",
    "enterprise", "events", "explore", "features", "gist", "issues", "join",
    "login", "logout", "marketplace", "new", "notifications", "organizations",
    "orgs", "pricing", "pulls", "search", "security", "settings", "site",
    "sponsors", "stars", "topics", "trending", "users", "watchings",
})


def init_session_state() -> None:
    """Initialize Streamlit session state variables."""
    if "profiles" not in st.session_state:
        st.session_state.profiles = []
    if "analysis_done" not in st.session_state:
        st.session_state.analysis_done = False


def get_token_from_env_or_input() -> str | None:
    """Get GitHub token from environment or sidebar input."""
    import os

    env_token = os.environ.get("GITHUB_TOKEN")
    input_token = st.session_state.get("github_token", "")
    return input_token if input_token else env_token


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

    # URL form: extract the first path segment after github.com
    url_match = _GITHUB_URL_RE.search(value)
    if url_match:
        candidate = url_match.group(1)
        if candidate.lower() in _GITHUB_NON_USER_PATHS:
            return None
        return candidate

    # Strip wrapping punctuation that often appears when pasting from chats
    value = value.strip("<>\"'()[]{}.,;")

    # @handle
    if value.startswith("@"):
        value = value[1:]

    # Drop trailing path/query junk if someone pasted a partial URL-ish string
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


def _display_value(value: Any, default: str = "N/A") -> Any:
    """Return value if meaningful, otherwise a placeholder like N/A."""
    if value is None:
        return default
    if isinstance(value, str) and not value.strip():
        return default
    if isinstance(value, (list, tuple, set, dict)) and not value:
        return default
    return value


def analyze_profiles(usernames: list[str], token: str | None) -> list[dict[str, Any]]:
    """Analyze multiple GitHub profiles.

    Args:
        usernames: List of GitHub usernames to analyze.
        token: GitHub API token.

    Returns:
        List of profile data dictionaries with scores.
    """
    client = GitHubAPIClient(token)
    results = []
    progress_bar = st.progress(0)
    status_text = st.empty()

    for i, username in enumerate(usernames):
        status_text.text(f"Analyzing {username}...")
        try:
            profile = fetch_user_profile(client, username)
            if not profile.get("error"):
                profile["score"] = calculate_profile_score(profile)
            results.append(profile)
        except Exception as e:
            results.append({"username": username, "error": str(e)})
        progress_bar.progress((i + 1) / len(usernames))
        time.sleep(0.5)

    progress_bar.empty()
    status_text.empty()
    return results


def convert_to_dataframe(profiles: list[dict]) -> pd.DataFrame:
    """Convert profile data to a pandas DataFrame for display.

    Missing text fields are shown as "N/A". Numeric fields keep 0 when empty
    so sorting/filtering still work.

    Args:
        profiles: List of profile data dictionaries.

    Returns:
        DataFrame with flattened data for table display.
    """
    rows = []
    for profile in profiles:
        bio = profile.get("bio") or ""
        bio_display = (bio[:100] + "...") if len(bio) > 100 else bio
        languages = profile.get("languages") or []
        languages_str = ", ".join(languages[:5]) if languages else ""
        row = {
            "Username": _display_value(profile.get("username")),
            "Name": _display_value(profile.get("name")),
            "Bio": _display_value(bio_display),
            "Company": _display_value(profile.get("company")),
            "Location": _display_value(profile.get("location")),
            "Public Repos": profile.get("public_repos") or 0,
            "Followers": profile.get("followers") or 0,
            "Total Stars": profile.get("total_stars") or 0,
            "Total Forks": profile.get("total_forks") or 0,
            "Score": profile.get("score") or 0,
            "Languages": _display_value(languages_str),
            "Has Repos": profile.get("has_repos") or False,
            "Error": profile.get("error") or "",
            "Profile URL": _display_value(profile.get("profile_url")),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def convert_to_csv(df: pd.DataFrame) -> str:
    """Convert DataFrame to CSV string for download.

    Args:
        df: DataFrame to convert.

    Returns:
        CSV string.
    """
    return df.to_csv(index=False)


def filter_by_language(df: pd.DataFrame, selected_languages: list[str]) -> pd.DataFrame:
    """Filter DataFrame by programming languages.

    Args:
        df: DataFrame to filter.
        selected_languages: List of languages to filter by.

    Returns:
        Filtered DataFrame.
    """
    if not selected_languages:
        return df
    mask = df["Languages"].apply(
        lambda x: any(lang.lower() in x.lower() for lang in selected_languages)
    )
    return df[mask]


def main() -> None:
    """Main application entry point."""
    init_session_state()

    st.title("GitHub Profile Reviewer")
    st.markdown("Bulk analyze GitHub profiles to shortlist candidates for interviews")

    with st.sidebar:
        st.header("Configuration")
        st.text_input(
            "GitHub Personal Access Token",
            key="github_token",
            type="password",
            help="Get your token from GitHub Settings > Developer settings > Personal access tokens. Required scopes: read:user, public_repo",
        )

        st.divider()
        st.markdown("**Rate Limit Status**")
        token = get_token_from_env_or_input()
        if token:
            client = GitHubAPIClient(token)
            status = client.get_rate_limit_status()
            st.metric("Remaining Requests", f"{status['remaining']}/{status['limit']}")
        else:
            st.warning("Enter token for higher rate limits (60 -> 5000/hour)")

        st.divider()
        st.markdown("""
        **How to get a GitHub Token:**
        1. Go to GitHub Settings
        2. Developer settings > Personal access tokens
        3. Generate new token (classic)
        4. Select scopes: `read:user`, `public_repo`
        5. Copy token and paste above
        """)

    st.subheader("Input GitHub Usernames")
    usernames_input = st.text_area(
        "Enter handles or profile URLs (one per line or comma-separated)",
        height=150,
        placeholder=(
            "torvalds\n"
            "@microsoft\n"
            "https://github.com/google\n"
            "github.com/facebook"
        ),
        key="usernames_input",
        help=(
            "Accepts bare handles (torvalds), @handles (@torvalds), "
            "and GitHub profile URLs (https://github.com/torvalds)."
        ),
    )

    col1, col2 = st.columns([1, 4])
    with col1:
        analyze_button = st.button("Analyze Profiles", type="primary", use_container_width=True)
    with col2:
        if st.session_state.analysis_done:
            if st.button("Clear Results", use_container_width=True):
                st.session_state.profiles = []
                st.session_state.analysis_done = False
                st.rerun()

    if analyze_button and usernames_input:
        usernames = parse_usernames(usernames_input)
        if not usernames:
            st.error("Please enter at least one valid username")
            return

        with st.spinner(f"Analyzing {len(usernames)} profiles..."):
            st.session_state.profiles = analyze_profiles(usernames, token)
            st.session_state.analysis_done = True

    if st.session_state.analysis_done and st.session_state.profiles:
        profiles = st.session_state.profiles
        df = convert_to_dataframe(profiles)

        error_profiles = df[df["Error"] != ""]
        valid_profiles = df[df["Error"] == ""]

        if not valid_profiles.empty:
            st.divider()
            st.subheader("Filter & Sort Results")

            col1, col2, col3 = st.columns(3)
            with col1:
                min_score = int(valid_profiles["Score"].min())
                max_score = int(valid_profiles["Score"].max())
                score_filter = st.slider(
                    "Minimum Score",
                    min_value=0,
                    max_value=100,
                    value=0,
                    help="Filter profiles by minimum score",
                )
            with col2:
                all_languages = []
                for langs in valid_profiles["Languages"]:
                    all_languages.extend([l.strip() for l in langs.split(",") if l.strip()])
                unique_languages = sorted(set(all_languages))
                selected_languages = st.multiselect(
                    "Filter by Language",
                    options=unique_languages,
                    default=[],
                    help="Filter profiles by programming languages",
                )
            with col3:
                sort_column = st.selectbox(
                    "Sort by",
                    options=["Score", "Followers", "Total Stars", "Total Forks", "Public Repos"],
                    index=0,
                )
                sort_ascending = st.checkbox("Ascending", value=False)

            filtered_profiles = valid_profiles[valid_profiles["Score"] >= score_filter]
            if selected_languages:
                filtered_profiles = filter_by_language(filtered_profiles, selected_languages)
            filtered_profiles = filtered_profiles.sort_values(
                by=sort_column, ascending=sort_ascending
            )

            st.markdown(f"**Showing {len(filtered_profiles)} of {len(valid_profiles)} profiles**")

            st.dataframe(
                filtered_profiles[
                    ["Username", "Name", "Score", "Followers", "Total Stars", "Languages", "Profile URL"]
                ],
                use_container_width=True,
                hide_index=True,
            )

            csv = convert_to_csv(filtered_profiles)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name="github_profiles.csv",
                mime="text/csv",
                type="primary",
            )

            with st.expander("View Top Repositories"):
                for _, row in filtered_profiles.iterrows():
                    username = row["Username"]
                    profile = next((p for p in profiles if p.get("username") == username), None)
                    if profile and profile.get("top_repos"):
                        st.markdown(f"**{username}**")
                        for repo in profile["top_repos"][:3]:
                            st.markdown(
                                f"- [{repo['name']}]({repo['url']}) "
                                f"⭐ {repo['stars']} 🍴 {repo['forks']} | {repo['language'] or 'N/A'}"
                            )
                        st.markdown("")

        if not error_profiles.empty:
            st.divider()
            st.subheader("Profiles with Errors")
            st.warning(f"{len(error_profiles)} profiles could not be analyzed:")
            for _, row in error_profiles.iterrows():
                st.markdown(f"- **{row['Username']}**: {row['Error']}")


if __name__ == "__main__":
    main()
