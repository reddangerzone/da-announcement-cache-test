from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable


STAT_KEYS = ("gymstrength", "gymdefense", "gymspeed", "gymdexterity")
STAT_LABELS = {
    "gymstrength": "Strength",
    "gymdefense": "Defense",
    "gymspeed": "Speed",
    "gymdexterity": "Dexterity",
}


@dataclass(frozen=True)
class TrainingSummary:
    total_energy: int = 0
    top_trainers: tuple[dict[str, Any], ...] = ()
    started_at: datetime | None = None
    updated_at: datetime | None = None
    stat_baseline_complete: bool = False


def load_energy_baseline(path: Path) -> tuple[dict[int, dict[str, Any]], datetime | None]:
    members: dict[int, dict[str, Any]] = {}
    captured_at: datetime | None = None
    with path.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            player_id = int(row["torn_id"])
            members[player_id] = {
                "name": row["username"].strip(),
                "gymenergy": int(row["gymenergy"]),
            }
            if captured_at is None:
                captured_at = datetime.fromtimestamp(int(row["captured_ts"]), UTC)
    return members, captured_at


def parse_contributors(payload: dict[str, Any] | None) -> dict[int, dict[str, Any]]:
    parsed: dict[int, dict[str, Any]] = {}
    for item in (payload or {}).get("contributors", []):
        if not isinstance(item, dict):
            continue
        try:
            player_id = int(item["id"])
            value = int(item["value"])
        except (KeyError, TypeError, ValueError):
            continue
        parsed[player_id] = {
            "name": str(item.get("username") or player_id),
            "value": value,
            "in_faction": bool(item.get("in_faction", True)),
        }
    return parsed


def load_stat_baseline(path: Path) -> dict[str, Any]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        return {}


def save_stat_baseline(
    path: Path,
    *,
    now: datetime,
    stat_snapshots: dict[str, dict[int, dict[str, Any]]],
) -> None:
    payload = {
        "captured_at": now.astimezone(UTC).isoformat(),
        "stats": {
            stat: {str(player_id): row["value"] for player_id, row in members.items()}
            for stat, members in stat_snapshots.items()
        },
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _complete_stat_snapshots(
    snapshots: dict[str, dict[int, dict[str, Any]]]
) -> bool:
    return all(snapshots.get(stat) for stat in STAT_KEYS)


def build_training_summary(
    *,
    energy_baseline: dict[int, dict[str, Any]],
    energy_snapshot: dict[int, dict[str, Any]],
    stat_baseline: dict[str, Any],
    stat_snapshots: dict[str, dict[int, dict[str, Any]]],
    started_at: datetime | None,
    now: datetime,
    maximum: int = 3,
) -> TrainingSummary:
    baseline_stats = stat_baseline.get("stats", {}) if isinstance(stat_baseline, dict) else {}
    stat_ready = all(
        isinstance(baseline_stats.get(stat), dict) and stat_snapshots.get(stat)
        for stat in STAT_KEYS
    )

    rows: list[dict[str, Any]] = []
    for player_id, current in energy_snapshot.items():
        baseline = energy_baseline.get(player_id, {"name": current["name"], "gymenergy": 0})
        energy = max(0, int(current["value"]) - int(baseline["gymenergy"]))
        favorite_stat = None
        favorite_energy = 0
        stat_energy: dict[str, int] = {}
        if stat_ready:
            for stat in STAT_KEYS:
                current_stat = stat_snapshots[stat].get(player_id, {}).get("value")
                starting_stat = baseline_stats[stat].get(str(player_id))
                if current_stat is None or starting_stat is None:
                    continue
                delta = max(0, int(current_stat) - int(starting_stat))
                stat_energy[STAT_LABELS[stat]] = delta
            if stat_energy:
                candidate_stat, candidate_energy = max(
                    stat_energy.items(), key=lambda item: (item[1], item[0])
                )
                if candidate_energy > 0:
                    favorite_stat, favorite_energy = candidate_stat, candidate_energy

        rows.append({
            "id": player_id,
            "name": current.get("name") or baseline["name"],
            "energy": energy,
            "top_stat": favorite_stat,
            "top_stat_energy": favorite_energy,
        })

    rows.sort(key=lambda row: (-row["energy"], row["name"].casefold()))
    # Sum member deltas rather than subtracting two roster-wide totals. The
    # contributors endpoint is scoped to current members, so departures,
    # arrivals, or reset counters must not erase energy already trained.
    total_energy = sum(row["energy"] for row in rows)
    return TrainingSummary(
        total_energy=total_energy,
        top_trainers=tuple(rows[:maximum]),
        started_at=started_at,
        updated_at=now,
        stat_baseline_complete=stat_ready,
    )

