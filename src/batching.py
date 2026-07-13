"""Parallel batch sizing and ETA helpers (pure, UI-free)."""

from __future__ import annotations

import math

# Parallel batch sizes: UI refreshes after each batch (Stop applies between batches).
BATCH_SIZE_AUTH = 10
BATCH_SIZE_UNAUTH = 5
MAX_WORKERS_AUTH = 10
MAX_WORKERS_UNAUTH = 5


def batch_config(token: str | None) -> tuple[int, int]:
    """Return (batch_size, max_workers) based on auth.

    Authenticated runs can fan out more; unauthenticated stays smaller so
    the 60 req/hour limit is not burned in one wave.
    """
    if token:
        return BATCH_SIZE_AUTH, MAX_WORKERS_AUTH
    return BATCH_SIZE_UNAUTH, MAX_WORKERS_UNAUTH


def format_batch_label(usernames: list[str]) -> str:
    """Short label for the batch currently in flight."""
    if not usernames:
        return ""
    if len(usernames) == 1:
        return f"@{usernames[0]}"
    preview = ", ".join(f"@{u}" for u in usernames[:3])
    if len(usernames) > 3:
        preview += f", +{len(usernames) - 3} more"
    return f"{len(usernames)} in parallel ({preview})"


def estimate_eta_seconds(
    batch_times: list[tuple[float, int]],
    remaining: int,
) -> float | None:
    """Estimate remaining seconds from average parallel-batch wall time.

    Args:
        batch_times: List of (batch_wall_seconds, batch_size) samples.
        remaining: Profiles still in the queue.
    """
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
