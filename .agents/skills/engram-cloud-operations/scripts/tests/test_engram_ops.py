"""Unit tests for engram_ops.py (doctor + grant parsing)."""

from __future__ import annotations

import json
import pathlib
import sys

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS_DIR))

import engram_ops  # noqa: E402


def load_fixture(name: str) -> dict[str, object]:
    return json.loads((FIXTURES / name).read_text())


def test_doctor_summary_warning_is_not_blocking() -> None:
    summary = engram_ops.parse_doctor_summary(load_fixture("doctor_ok.json"))
    assert summary["blocking"] is False
    assert summary["warnings"] == 1
    assert summary["ok"] == 9


def test_doctor_summary_blocks_on_error_and_blocked() -> None:
    summary = engram_ops.parse_doctor_summary(load_fixture("doctor_blocked.json"))
    assert summary["blocking"] is True
    assert set(summary["failing"].split(",")) == {
        "sync_mutation_required_fields",
        "orphaned_observation_session",
    }


def test_repair_actions_empty_means_stop() -> None:
    actions = engram_ops.repair_actions(load_fixture("repair_empty.json"))
    assert actions["empty"] is True
    assert actions["action_count"] == 0


def test_repair_actions_counts_non_empty() -> None:
    actions = engram_ops.repair_actions(load_fixture("repair_actions.json"))
    assert actions["empty"] is False
    assert actions["action_count"] == 1


def test_grant_find_absent_and_present() -> None:
    assert engram_ops.grant_find(load_fixture("grants_list_empty.json"), "example-project-b") == {
        "present": False,
        "created_at": "",
    }
    found = engram_ops.grant_find(load_fixture("grants_list_present.json"), "example-project-b")
    assert found["present"] is True
    assert found["created_at"] == "2026-10-04T12:00:00Z"


def test_grant_created_reads_plain_and_nested() -> None:
    assert engram_ops.grant_created(load_fixture("grant_post.json"))["created_at"] == "2026-10-04T12:00:00Z"
    nested = {"grant": {"created_at": "2026-01-01T00:00:00Z"}}
    assert engram_ops.grant_created(nested)["created_at"] == "2026-01-01T00:00:00Z"
