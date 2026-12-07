from datetime import UTC, datetime
from pathlib import Path

from training_tracker import build_training_summary, load_energy_baseline, parse_contributors


def test_energy_baseline_matches_rosti_snapshot() -> None:
    members, captured_at = load_energy_baseline(Path("training_energy_start.csv"))
    assert len(members) == 73
    assert sum(row["gymenergy"] for row in members.values()) == 5_313_170
    assert captured_at == datetime(2026, 12, 7, 16, 44, 30, tzinfo=UTC)


def test_training_deltas_and_top_stat() -> None:
    energy_baseline = {
        1: {"name": "Alpha", "gymenergy": 100},
        2: {"name": "Beta", "gymenergy": 200},
    }
    energy_snapshot = parse_contributors({"contributors": [
        {"id": 1, "username": "Alpha", "value": 180, "in_faction": True},
        {"id": 2, "username": "Beta", "value": 330, "in_faction": True},
    ]})
    stat_baseline = {"stats": {
        "gymstrength": {"1": 10, "2": 10},
        "gymdefense": {"1": 10, "2": 10},
        "gymspeed": {"1": 10, "2": 10},
        "gymdexterity": {"1": 10, "2": 10},
    }}
    stat_snapshots = {
        "gymstrength": {1: {"value": 70}, 2: {"value": 20}},
        "gymdefense": {1: {"value": 20}, 2: {"value": 110}},
        "gymspeed": {1: {"value": 20}, 2: {"value": 30}},
        "gymdexterity": {1: {"value": 20}, 2: {"value": 20}},
    }
    summary = build_training_summary(
        energy_baseline=energy_baseline,
        energy_snapshot=energy_snapshot,
        stat_baseline=stat_baseline,
        stat_snapshots=stat_snapshots,
        started_at=datetime(2026, 12, 7, tzinfo=UTC),
        now=datetime(2026, 12, 8, tzinfo=UTC),
    )
    assert summary.total_energy == 210
    assert summary.top_trainers[0]["name"] == "Beta"
    assert summary.top_trainers[0]["energy"] == 130
    assert summary.top_trainers[0]["top_stat"] == "Defense"


def test_roster_changes_do_not_erase_training_energy() -> None:
    summary = build_training_summary(
        energy_baseline={
            1: {"name": "Departed", "gymenergy": 10_000},
            2: {"name": "Trainer", "gymenergy": 100},
        },
        energy_snapshot={
            2: {"name": "Trainer", "value": 350, "in_faction": True},
        },
        stat_baseline={},
        stat_snapshots={},
        started_at=datetime(2026, 12, 7, tzinfo=UTC),
        now=datetime(2026, 12, 8, tzinfo=UTC),
    )
    assert summary.total_energy == 250


def test_zero_stat_deltas_remain_unlabelled() -> None:
    summary = build_training_summary(
        energy_baseline={1: {"name": "Trainer", "gymenergy": 100}},
        energy_snapshot={1: {"name": "Trainer", "value": 200, "in_faction": True}},
        stat_baseline={"stats": {
            "gymstrength": {"1": 10}, "gymdefense": {"1": 10},
            "gymspeed": {"1": 10}, "gymdexterity": {"1": 10},
        }},
        stat_snapshots={
            "gymstrength": {1: {"value": 10}}, "gymdefense": {1: {"value": 10}},
            "gymspeed": {1: {"value": 10}}, "gymdexterity": {1: {"value": 10}},
        },
        started_at=datetime(2026, 12, 7, tzinfo=UTC),
        now=datetime(2026, 12, 8, tzinfo=UTC),
    )
    assert summary.top_trainers[0]["top_stat"] is None

