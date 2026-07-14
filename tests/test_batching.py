"""Tests for parallel batch config and ETA helpers."""

import pytest
from src.batching import (
    BATCH_SIZE_AUTH,
    BATCH_SIZE_UNAUTH,
    MAX_WORKERS_AUTH,
    MAX_WORKERS_UNAUTH,
    batch_config,
    estimate_eta_seconds,
    format_batch_label,
    format_duration,
)


def test_batch_config_authenticated() -> None:
    size, workers = batch_config("ghp_token")
    assert size == BATCH_SIZE_AUTH == 10
    assert workers == MAX_WORKERS_AUTH == 10


def test_batch_config_unauthenticated() -> None:
    size, workers = batch_config(None)
    assert size == BATCH_SIZE_UNAUTH == 5
    assert workers == MAX_WORKERS_UNAUTH == 5
    size_empty, workers_empty = batch_config("")
    assert size_empty == BATCH_SIZE_UNAUTH
    assert workers_empty == MAX_WORKERS_UNAUTH


def test_format_batch_label() -> None:
    assert format_batch_label([]) == ""
    assert format_batch_label(["alice"]) == "@alice"
    assert format_batch_label(["a", "b"]) == "2 in parallel (@a, @b)"
    label = format_batch_label(["a", "b", "c", "d", "e"])
    assert label.startswith("5 in parallel")
    assert "+2 more" in label


def test_estimate_eta_seconds() -> None:
    assert estimate_eta_seconds([], 10) is None
    assert estimate_eta_seconds([(2.0, 5)], 0) is None
    # one batch of 5 took 2s wall → remaining 10 → 2 more batches → ~4s
    eta = estimate_eta_seconds([(2.0, 5)], 10)
    assert eta == pytest.approx(4.0)


def test_format_duration() -> None:
    assert format_duration(12) == "~12s"
    assert format_duration(75) == "~1m 15s"
    assert format_duration(3661) == "~1h 1m"
