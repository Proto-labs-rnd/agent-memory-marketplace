"""Data models for the Agent Memory Marketplace."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class TradeStatus(Enum):
    """Lifecycle stages of a skill trade."""

    PROPOSED = "proposed"
    NEGOTIATING = "negotiating"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Skill:
    """A learned skill or pattern that can be traded between agents.

    Attributes:
        skill_id: Unique identifier (e.g. ``"agent_a_parallel_execution_0"``).
        provider_id: ID of the agent that created this skill.
        version: Incremental version number.
        genome: The actual pattern / code / knowledge payload.
        fitness_score: How well this skill performed for the provider (0–100).
        domain: Task domain tag (e.g. ``"io_bound"``, ``"task_type_x"``).
        created_at: ISO-8601 timestamp.
    """

    skill_id: str
    provider_id: str
    version: int = 1
    genome: str = ""
    fitness_score: float = 0.0
    domain: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class Trade:
    """A negotiation record between a buyer and a seller for a skill.

    Attributes:
        trade_id: Unique trade identifier.
        seller_id: Agent offering the skill.
        buyer_id: Agent requesting the skill.
        skill_id: The skill being traded.
        status: Current stage of the trade lifecycle.
        seller_price: Reputation risk cost to the seller.
        buyer_value: Perceived value to the buyer.
        fitness_delta: Actual fitness change observed after adoption (set post-trade).
    """

    trade_id: str
    seller_id: str
    buyer_id: str
    skill_id: str
    status: TradeStatus = TradeStatus.PROPOSED
    seller_price: float = 5.0
    buyer_value: float = 0.0
    fitness_delta: Optional[float] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = self.status.value
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class ReputationSnapshot:
    """Immutable view of an agent's marketplace reputation."""

    provider_id: str
    trades_completed: int = 0
    avg_fitness_delta: float = 0.0
    success_rate: float = 0.0
    reputation_score: float = 50.0

    def to_dict(self) -> dict:
        return asdict(self)
