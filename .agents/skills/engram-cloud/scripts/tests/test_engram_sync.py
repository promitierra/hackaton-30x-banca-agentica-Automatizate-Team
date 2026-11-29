"""Unit tests for engram_sync.py (pure parsing + convergence decisions)."""

from __future__ import annotations

import pathlib
import subprocess
import sys

import pytest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS_DIR))

import engram_sync  # noqa: E402


def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text()


def test_parse_sync_status_reads_three_counters() -> None:
    counts = engram_sync.parse_sync_status(read_fixture("sync_initial.txt"))
    assert counts == {"local": 0, "remote": 8, "pending": 8}


def test_parse_sync_status_missing_counter_raises() -> None:
    with pytest.raises(ValueError):
        engram_sync.parse_sync_status(read_fixture("sync_malformed.txt"))


@pytest.mark.parametrize(
    ("current", "previous", "expected"),
    [
        # First snapshot is never treated as converged; push local.
        ((0, 0, 0), None, "export"),
        # Real two-pass sequence: 0/8/8 -> 8/8/0 -> 9/10/1 -> 10/10/0 -> stable.
        ((0, 8, 8), None, "import"),
        ((8, 8, 0), (0, 8, 8), "export"),
        ((9, 10, 1), (8, 8, 0), "import"),
        ((10, 10, 0), (9, 10, 1), "export"),
        ((10, 10, 0), (10, 10, 0), "converged"),
        # A repeated snapshot that never balances is stuck, never forced.
        ((6, 5, 0), (6, 5, 0), "stuck"),
    ],
)
def test_decide_table(current, previous, expected) -> None:
    local, remote, pending = current
    if previous is None:
        prev = (None, None, None)
    else:
        prev = previous
    assert engram_sync.decide(local, remote, pending, *prev) == expected


def test_decide_cli_negative_sentinel_means_no_previous() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "engram_sync.py"), "decide", "0", "8", "8", "-1", "-1", "-1"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "import"


def test_parse_status_cli_emits_tsv() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "engram_sync.py"), "parse-status"],
        input=read_fixture("sync_converged.txt"),
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "10\t10\t0"
