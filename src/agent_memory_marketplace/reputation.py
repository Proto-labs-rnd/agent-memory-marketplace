"""Reputation ledger — track provider trust from trade outcomes."""

from __future__ import annotations

import logging
from typing import Dict, List, Tuple

from .models import ReputationSnapshot

logger = logging.getLogger(__name__)


class ReputationLedger:
    """Maintains per-provider reputation scores derived from trade outcomes.

    Scoring formula::

        reputation = min(100, 50 + success_rate * 25 + min(avg_delta * 2, 25))

    A provider starts at 50 (neutral). Successful trades push the score toward
    100; failed trades (negative fitness delta) pull it below 50.
    """

    def __init__(self) -> None:
        self._ledger: Dict[str, List[Tuple[str, float]]] = {}

    def record_trade(self, provider_id: str, buyer_id: str, fitness_delta: float) -> None:
        """Record the outcome of a completed trade."""
        self._ledger.setdefault(provider_id, []).append((buyer_id, fitness_delta))
        logger.info("Recorded trade outcome: provider=%s buyer=%s delta=%.2f",
                     provider_id, buyer_id, fitness_delta)

    def get_reputation(self, provider_id: str) -> ReputationSnapshot:
        """Return the current reputation snapshot for *provider_id*."""
        if provider_id not in self._ledger:
            return ReputationSnapshot(provider_id=provider_id)

        trades = self._ledger[provider_id]
        deltas = [d for _, d in trades]
        successful = sum(1 for d in deltas if d > 0)
        n = len(trades)

        avg_delta = sum(deltas) / n if n else 0.0
        success_rate = successful / n if n else 0.0
        score = min(100.0, 50.0 + success_rate * 25.0 + min(avg_delta * 2.0, 25.0))

        return ReputationSnapshot(
            provider_id=provider_id,
            trades_completed=n,
            avg_fitness_delta=round(avg_delta, 2),
            success_rate=round(success_rate, 2),
            reputation_score=round(score, 1),
        )

    def top_providers(self, limit: int = 10) -> List[ReputationSnapshot]:
        """Return the highest-rated providers, sorted descending."""
        snapshots = [self.get_reputation(pid) for pid in self._ledger]
        snapshots.sort(key=lambda s: s.reputation_score, reverse=True)
        return snapshots[:limit]
