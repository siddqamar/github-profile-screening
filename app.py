"""Streamlit application for GitHub Profile Reviewer."""

import math
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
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

# Parallel batch sizes: UI refreshes after each batch (Stop applies between batches).
_BATCH_SIZE_AUTH = 10
_BATCH_SIZE_UNAUTH = 5
_MAX_WORKERS_AUTH = 10
_MAX_WORKERS_UNAUTH = 5


def init_session_state() -> None:
    """Initialize Streamlit session state for progressive analysis jobs."""
    defaults: dict[str, Any] = {
        "profiles": [],
        "job_queue": [],
        "job_total": 0,
        "job_running": False,
        "job_paused": False,
        "job_current": None,
        # list of (batch_wall_seconds, batch_size) for ETA under parallelism
        "job_batch_durations": [],
        "analysis_done": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    # Drop legacy key from earlier progressive implementation
    st.session_state.pop("job_durations", None)


def get_token_from_env_or_input() -> str | None:
    """Get GitHub token from environment or sidebar input."""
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


def _display_value(value: Any, default: str = "N/A") -> Any:
    """Return value if meaningful, otherwise a placeholder like N/A."""
    if value is None:
        return default
    if isinstance(value, str) and not value.strip():
        return default
    if isinstance(value, (list, tuple, set, dict)) and not value:
        return default
    return value


def batch_config(token: str | None) -> tuple[int, int]:
    """Return (batch_size, max_workers) based on auth.

    Authenticated runs can fan out more; unauthenticated stays smaller so
    the 60 req/hour limit is not burned in one wave.
    """
    if token:
        return _BATCH_SIZE_AUTH, _MAX_WORKERS_AUTH
    return _BATCH_SIZE_UNAUTH, _MAX_WORKERS_UNAUTH


def start_job(usernames: list[str], *, replace_profiles: bool = True) -> None:
    """Start (or re-queue) a progressive analysis job.

    Args:
        usernames: Usernames still to process.
        replace_profiles: If True, clear prior results. If False, keep them
            (used for resume / retry-failed).
    """
    if replace_profiles:
        st.session_state.profiles = []
        st.session_state.job_batch_durations = []
        st.session_state.job_total = len(usernames)
    else:
        # Append remaining work; total = already done + new queue
        st.session_state.job_total = len(st.session_state.profiles) + len(usernames)

    st.session_state.job_queue = list(usernames)
    st.session_state.job_running = True
    st.session_state.job_paused = False
    st.session_state.job_current = None
    st.session_state.analysis_done = False


def stop_job() -> None:
    """Pause the job; keep completed profiles and remaining queue.

    Safe as a Streamlit ``on_click`` callback so pause applies before the
    next batch is fetched on the following run.
    """
    st.session_state.job_running = False
    st.session_state.job_paused = True
    st.session_state.job_current = None


def resume_job() -> None:
    """Continue a paused job (``on_click`` callback)."""
    if st.session_state.job_queue:
        st.session_state.job_running = True
        st.session_state.job_paused = False


def clear_job() -> None:
    """Reset all job state and results (``on_click`` callback)."""
    st.session_state.profiles = []
    st.session_state.job_queue = []
    st.session_state.job_total = 0
    st.session_state.job_running = False
    st.session_state.job_paused = False
    st.session_state.job_current = None
    st.session_state.job_batch_durations = []
    st.session_state.analysis_done = False
    st.session_state.pop("job_error", None)


def retry_failed_job() -> None:
    """Drop failed rows and re-queue those usernames (``on_click`` callback)."""
    failed = [
        p["username"]
        for p in st.session_state.profiles
        if p.get("error") and p.get("username")
    ]
    if not failed:
        return
    st.session_state.profiles = [
        p for p in st.session_state.profiles if not p.get("error")
    ]
    start_job(failed, replace_profiles=False)


def fetch_one_profile(client: GitHubAPIClient, username: str) -> dict[str, Any]:
    """Fetch and score a single profile; never raises to the caller.

    Returns a profile dict, with an ``error`` key on failure.
    """
    try:
        profile = fetch_user_profile(client, username)
        if not profile.get("error"):
            profile["score"] = calculate_profile_score(profile)
        return profile
    except Exception as e:  # noqa: BLE001 — surface any API/network failure as row error
        return {"username": username, "error": str(e)}


def _fetch_profile_worker(token: str | None, username: str) -> dict[str, Any]:
    """Thread worker: own client/session so requests stay thread-safe."""
    client = GitHubAPIClient(token)
    return fetch_one_profile(client, username)


def _format_batch_label(usernames: list[str]) -> str:
    """Short label for the batch currently in flight."""
    if not usernames:
        return ""
    if len(usernames) == 1:
        return f"@{usernames[0]}"
    preview = ", ".join(f"@{u}" for u in usernames[:3])
    if len(usernames) > 3:
        preview += f", +{len(usernames) - 3} more"
    return f"{len(usernames)} in parallel ({preview})"


def process_job_batch(token: str | None) -> None:
    """Fetch one parallel batch from the queue, then return.

    Up to 5 (no token) or 10 (token) profiles are requested concurrently.
    Streamlit reruns after each batch so the UI updates and Stop can apply
    between batches. Partial results stay in session_state.
    """
    if not st.session_state.job_running or st.session_state.job_paused:
        return
    if not st.session_state.job_queue:
        st.session_state.job_running = False
        st.session_state.job_current = None
        st.session_state.analysis_done = True
        return

    batch_size, max_workers = batch_config(token)
    batch: list[str] = st.session_state.job_queue[:batch_size]
    st.session_state.job_queue = st.session_state.job_queue[batch_size:]
    st.session_state.job_current = _format_batch_label(batch)

    started = time.perf_counter()
    results_by_user: dict[str, dict[str, Any]] = {}
    workers = min(len(batch), max_workers)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_map = {
            executor.submit(_fetch_profile_worker, token, username): username
            for username in batch
        }
        for future in as_completed(future_map):
            username = future_map[future]
            try:
                results_by_user[username] = future.result()
            except Exception as e:  # noqa: BLE001
                results_by_user[username] = {"username": username, "error": str(e)}

    # Preserve input order within the batch
    ordered = [results_by_user[u] for u in batch]
    elapsed = time.perf_counter() - started
    st.session_state.job_batch_durations = [
        *st.session_state.job_batch_durations,
        (elapsed, len(batch)),
    ]
    st.session_state.profiles = [*st.session_state.profiles, *ordered]
    st.session_state.job_current = None

    if not st.session_state.job_queue:
        st.session_state.job_running = False
        st.session_state.job_paused = False
        st.session_state.analysis_done = True
    # Caller will st.rerun() while work remains


def job_counts() -> dict[str, int]:
    """Return done / failed / remaining / total counters for the active job."""
    profiles: list[dict] = st.session_state.profiles
    done = len(profiles)
    failed = sum(1 for p in profiles if p.get("error"))
    remaining = len(st.session_state.job_queue)
    total = st.session_state.job_total or (done + remaining)
    return {
        "done": done,
        "failed": failed,
        "succeeded": done - failed,
        "remaining": remaining,
        "total": total,
    }


def estimate_eta_seconds() -> float | None:
    """Estimate remaining seconds from average parallel-batch wall time."""
    batch_times: list[tuple[float, int]] = st.session_state.job_batch_durations
    remaining = len(st.session_state.job_queue)
    if not batch_times or remaining <= 0:
        return None
    avg_wall = sum(wall for wall, _ in batch_times) / len(batch_times)
    avg_size = sum(size for _, size in batch_times) / len(batch_times)
    remaining_batches = math.ceil(remaining / max(avg_size, 1))
    return avg_wall * remaining_batches


def format_duration(seconds: float) -> str:
    """Human-readable duration for ETA display."""
    seconds = max(0, int(round(seconds)))
    if seconds < 60:
        return f"~{seconds}s"
    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        return f"~{minutes}m {secs}s"
    hours, minutes = divmod(minutes, 60)
    return f"~{hours}h {minutes}m"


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
    """Convert DataFrame to CSV string for download."""
    return df.to_csv(index=False)


def filter_by_language(df: pd.DataFrame, selected_languages: list[str]) -> pd.DataFrame:
    """Filter DataFrame by programming languages."""
    if not selected_languages:
        return df
    mask = df["Languages"].apply(
        lambda x: any(lang.lower() in x.lower() for lang in selected_languages)
    )
    return df[mask]


def render_job_status() -> None:
    """Render progress strip while a job is running or paused mid-way."""
    counts = job_counts()
    total = max(counts["total"], 1)
    fraction = min(counts["done"] / total, 1.0)
    eta = estimate_eta_seconds()
    eta_text = format_duration(eta) if eta is not None else "calculating…"
    current = st.session_state.job_current

    if st.session_state.job_running:
        st.info(
            f"**Processing** (parallel batches) · {counts['done']} / {counts['total']} done · "
            f"{counts['succeeded']} ok · {counts['failed']} failed · "
            f"{counts['remaining']} remaining · ETA {eta_text}"
            + (f" · batch: {current}" if current else "")
        )
        st.progress(fraction, text=f"Analyzing profiles… {counts['done']}/{counts['total']}")
    elif st.session_state.job_paused and counts["remaining"] > 0:
        st.warning(
            f"**Paused** · {counts['done']} / {counts['total']} saved · "
            f"{counts['failed']} failed · {counts['remaining']} still in queue. "
            "Use **Resume** to continue or **Download CSV** for partial results."
        )
        st.progress(fraction, text=f"Paused at {counts['done']}/{counts['total']}")
    elif st.session_state.analysis_done and counts["total"] > 0:
        st.success(
            f"**Completed** · {counts['done']} / {counts['total']} · "
            f"{counts['succeeded']} ok · {counts['failed']} failed"
        )


def render_results(profiles: list[dict], *, partial: bool = False) -> None:
    """Render filterable results table, CSV export, and error list.

    Args:
        profiles: Profile dicts accumulated so far.
        partial: True when more work may still be pending (live/paused view).
    """
    if not profiles:
        return

    df = convert_to_dataframe(profiles)
    error_profiles = df[df["Error"] != ""]
    valid_profiles = df[df["Error"] == ""]

    st.divider()
    title = "Live results" if partial else "Filter & Sort Results"
    st.subheader(title)

    if partial:
        st.caption(
            "Results appear after each parallel batch (5 without a token, 10 with). "
            "You can download a partial CSV anytime."
        )

    # Always offer CSV of whatever we have so far
    csv_all = convert_to_csv(df)
    st.download_button(
        label="Download partial CSV" if partial else "Download all results (CSV)",
        data=csv_all,
        file_name="github_profiles_partial.csv" if partial else "github_profiles.csv",
        mime="text/csv",
        key="download_all_csv",
    )

    if not valid_profiles.empty:
        col1, col2, col3 = st.columns(3)
        with col1:
            score_filter = st.slider(
                "Minimum Score",
                min_value=0,
                max_value=100,
                value=0,
                help="Filter profiles by minimum score",
                key="score_filter",
            )
        with col2:
            all_languages: list[str] = []
            for langs in valid_profiles["Languages"]:
                if langs == "N/A":
                    continue
                all_languages.extend([lang.strip() for lang in langs.split(",") if lang.strip()])
            unique_languages = sorted(set(all_languages))
            selected_languages = st.multiselect(
                "Filter by Language",
                options=unique_languages,
                default=[],
                help="Filter profiles by programming languages",
                key="language_filter",
            )
        with col3:
            sort_column = st.selectbox(
                "Sort by",
                options=["Score", "Followers", "Total Stars", "Total Forks", "Public Repos"],
                index=0,
                key="sort_column",
            )
            sort_ascending = st.checkbox("Ascending", value=False, key="sort_asc")

        filtered_profiles = valid_profiles[valid_profiles["Score"] >= score_filter]
        if selected_languages:
            filtered_profiles = filter_by_language(filtered_profiles, selected_languages)
        filtered_profiles = filtered_profiles.sort_values(
            by=sort_column, ascending=sort_ascending
        )

        st.markdown(
            f"**Showing {len(filtered_profiles)} of {len(valid_profiles)} successful profiles**"
            + (f" · {len(error_profiles)} with errors" if not error_profiles.empty else "")
        )

        st.dataframe(
            filtered_profiles[
                ["Username", "Name", "Score", "Followers", "Total Stars", "Languages", "Profile URL"]
            ],
            use_container_width=True,
            hide_index=True,
        )

        csv = convert_to_csv(filtered_profiles)
        st.download_button(
            label="Download filtered CSV",
            data=csv,
            file_name="github_profiles_filtered.csv",
            mime="text/csv",
            type="primary",
            key="download_filtered_csv",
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
    elif not error_profiles.empty:
        st.info("No successful profiles yet — see errors below. Keep waiting or retry failed.")

    if not error_profiles.empty:
        st.divider()
        st.subheader("Profiles with Errors")
        st.warning(f"{len(error_profiles)} profile(s) could not be analyzed:")
        for _, row in error_profiles.iterrows():
            st.markdown(f"- **{row['Username']}**: {row['Error']}")


def main() -> None:
    """Main application entry point."""
    init_session_state()
    token = get_token_from_env_or_input()

    # Advance the job before rendering controls so button state matches reality.
    continue_after_render = False
    if st.session_state.job_running and not st.session_state.job_paused:
        batch_size, _ = batch_config(token)
        pending = st.session_state.job_queue
        n = min(len(pending), batch_size) if pending else 0
        spinner_label = (
            f"Fetching {n} profile{'s' if n != 1 else ''} in parallel…"
            if n
            else "Processing…"
        )
        with st.spinner(spinner_label):
            process_job_batch(token)
        if st.session_state.job_running and st.session_state.job_queue:
            continue_after_render = True

    st.title("GitHub Profile Reviewer")
    st.markdown("Bulk analyze GitHub profiles to shortlist candidates for interviews")

    with st.sidebar:
        st.header("Configuration")
        st.text_input(
            "GitHub Personal Access Token",
            key="github_token",
            type="password",
            help=(
                "Get your token from GitHub Settings > Developer settings > "
                "Personal access tokens. Required scopes: read:user, public_repo"
            ),
        )

        st.divider()
        st.markdown("**Rate Limit Status**")
        if token:
            client = GitHubAPIClient(token)
            status = client.get_rate_limit_status()
            st.metric("Remaining Requests", f"{status['remaining']}/{status['limit']}")
        else:
            st.warning("Enter token for higher rate limits (60 → 5000/hour)")

        st.divider()
        st.markdown("""
        **How to get a GitHub Token:**
        1. Go to GitHub Settings
        2. Developer settings > Personal access tokens
        3. Generate new token (classic)
        4. Select scopes: `read:user`, `public_repo`
        5. Copy token and paste above
        """)

        st.divider()
        st.markdown("""
        **About processing**
        - Profiles are fetched in **parallel batches** (5 without token, 10 with)
        - UI refreshes after each batch; Stop applies between batches
        - Partial results survive Stop / pause
        - Use a token for large lists (higher rate limits + larger batches)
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
        disabled=st.session_state.job_running,
    )

    is_running = st.session_state.job_running
    is_paused = st.session_state.job_paused and bool(st.session_state.job_queue)
    has_results = bool(st.session_state.profiles)
    failed_usernames = [
        p["username"]
        for p in st.session_state.profiles
        if p.get("error") and p.get("username")
    ]

    cols = st.columns(5)
    with cols[0]:
        analyze_button = st.button(
            "Analyze Profiles",
            type="primary",
            use_container_width=True,
            disabled=is_running or not (usernames_input or "").strip(),
        )
    with cols[1]:
        # on_click runs at the start of the *next* run, before process_job_batch
        st.button(
            "Stop",
            use_container_width=True,
            disabled=not is_running,
            help="Pause after the current parallel batch finishes. Results so far are kept.",
            on_click=stop_job,
        )
    with cols[2]:
        st.button(
            "Resume",
            use_container_width=True,
            disabled=not is_paused,
            help="Continue the remaining queue.",
            on_click=resume_job,
        )
    with cols[3]:
        st.button(
            "Retry failed",
            use_container_width=True,
            disabled=is_running or not failed_usernames,
            help="Re-queue only profiles that failed.",
            on_click=retry_failed_job,
        )
    with cols[4]:
        st.button(
            "Clear",
            use_container_width=True,
            disabled=is_running or (not has_results and not is_paused),
            on_click=clear_job,
        )

    if analyze_button and usernames_input:
        usernames = parse_usernames(usernames_input)
        if not usernames:
            st.error("Please enter at least one valid username or GitHub profile URL.")
        else:
            if not token and len(usernames) > 20:
                st.warning(
                    f"You entered **{len(usernames)}** profiles without a token "
                    f"(~{len(usernames) * 2} API calls). Unauthenticated limit is "
                    "60 requests/hour — add a token for large lists."
                )
            start_job(usernames, replace_profiles=True)
            st.rerun()

    # Status + growing results (partial while running/paused with queue left)
    show_results = (
        st.session_state.profiles
        or st.session_state.job_running
        or st.session_state.job_paused
        or st.session_state.analysis_done
    )
    if show_results:
        render_job_status()
        if st.session_state.profiles:
            render_results(
                st.session_state.profiles,
                partial=bool(st.session_state.job_queue),
            )

    # Schedule next batch after the UI has painted this run's results.
    if continue_after_render:
        time.sleep(0.05)
        st.rerun()


if __name__ == "__main__":
    main()
