from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Literal

WarLabel = Literal["negotiating", "real", "termed"]


@dataclass(frozen=True)
class CalendarEvent:
    title: str
    starts_at: datetime
    ends_at: datetime | None = None
    description: str = ""
    source: Literal["torn", "faction"] = "faction"
    kind: Literal["event", "competition", "faction"] = "faction"
    fixed_start_time: bool = True

    def to_dict(self) -> dict[str, Any]:
        record = asdict(self)
        record["starts_at"] = self.starts_at.isoformat()
        record["ends_at"] = self.ends_at.isoformat() if self.ends_at else None
        return record


@dataclass(frozen=True)
class AnnouncementState:
    mode: Literal["active_war", "matched", "awaiting_matchmaking", "not_enlisted", "stale"]
    headline: str
    target_at: datetime | None = None
    opponent_name: str | None = None
    opponent_id: int | None = None
    war_id: int | None = None
    war_label: WarLabel | None = None
    notes: str = ""
    events: tuple[CalendarEvent, ...] = field(default_factory=tuple)
    generated_at: datetime | None = None
    stale_reason: str | None = None
    halloween_active: bool = False
    chain_current: int = 0
    chain_target: int = 50_000
    chain_rate_per_hour: float | None = None
    chain_estimated_finish: datetime | None = None
    chain_session_id: str | None = None
    chain_members: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    faction_members: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    chain_top_hitters: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    awards_today: int = 0
    awards_event_total: int = 0
    awards_tracking_started_at: datetime | None = None
    awards_last_updated_at: datetime | None = None
    awards_first_day_partial: bool = True
    award_top_earners: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    training_active: bool = False
    training_energy_used: int = 0
    training_top_trainers: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    training_started_at: datetime | None = None
    training_updated_at: datetime | None = None
    training_stat_baseline_complete: bool = False

    def to_dict(self) -> dict[str, Any]:
        record = asdict(self)
        for key in (
            "target_at", "generated_at", "chain_estimated_finish",
            "awards_tracking_started_at", "awards_last_updated_at",
            "training_started_at", "training_updated_at",
        ):
            value = record[key]
            record[key] = value.isoformat() if value else None
        record["events"] = [event.to_dict() for event in self.events]
        record["chain_members"] = list(self.chain_members)
        record["chain_top_hitters"] = list(self.chain_top_hitters)
        record["award_top_earners"] = list(self.award_top_earners)
        record["training_top_trainers"] = list(self.training_top_trainers)
        return record
