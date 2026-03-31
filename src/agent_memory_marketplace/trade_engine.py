"""Trade engine — negotiate and execute skill trades between agents."""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from .models import Skill, Trade, TradeStatus
from .registry import SkillRegistry
from .reputation import ReputationLedger

logger = logging.getLogger(__name__)

# Default threshold below which a buyer rejects a trade.
DEFAULT_VALUE_THRESHOLD = 40.0


class TradeEngine:
    """Orchestrates the lifecycle of skill trades.

    1. **Propose** — a buyer requests a skill from a seller.
    2. **Negotiate** — simple threshold logic decides accept / reject.
    3. **Execute** — the buyer adopts the skill, the reputation ledger is updated.
    """

    def __init__(
        self,
        registry: SkillRegistry,
        ledger: ReputationLedger,
        value_threshold: float = DEFAULT_VALUE_THRESHOLD,
    ) -> None:
        self._registry = registry
        self._ledger = ledger
        self._trades: Dict[str, Trade] = {}
        self._counter = 0
        self._value_threshold = value_threshold

    # -- trade lifecycle ----------------------------------------------------

    def propose_trade(
        self,
        seller_id: str,
        buyer_id: str,
        skill_id: str,
    ) -> Optional[Trade]:
        """Buyer proposes to acquire a skill from the seller.

        Returns a :class:`Trade` in ``PROPOSED`` state, or ``None`` if the
        skill doesn't exist or doesn't belong to *seller_id*.
        """
        skill = self._registry.get(skill_id)
        if skill is None or skill.provider_id != seller_id:
            logger.warning("Propose rejected: skill %s not found or wrong seller", skill_id)
            return None

        self._counter += 1
        trade_id = f"trade_{self._counter}"

        seller_rep = self._ledger.get_reputation(seller_id)
        perceived_value = skill.fitness_score + (seller_rep.reputation_score - 50.0) * 0.5

        trade = Trade(
            trade_id=trade_id,
            seller_id=seller_id,
            buyer_id=buyer_id,
            skill_id=skill_id,
            seller_price=5.0,
            buyer_value=perceived_value,
        )
        self._trades[trade_id] = trade
        logger.info("Trade proposed: %s (skill=%s buyer=%s value=%.1f)",
                     trade_id, skill_id, buyer_id, perceived_value)
        return trade

    def negotiate(self, trade_id: str, willingness: float = 1.0) -> bool:
        """Run threshold negotiation on a proposed trade.

        *willingness* (0–1) adjusts the buyer's value threshold.
        Returns ``True`` if the trade was accepted.
        """
        trade = self._trades.get(trade_id)
        if trade is None or trade.status != TradeStatus.PROPOSED:
            return False

        effective_value = trade.buyer_value * willingness
        if effective_value > self._value_threshold:
            trade.status = TradeStatus.ACCEPTED
            logger.info("Trade %s accepted (value=%.1f > threshold=%.1f)",
                        trade_id, effective_value, self._value_threshold)
            return True

        trade.status = TradeStatus.REJECTED
        logger.info("Trade %s rejected (value=%.1f <= threshold=%.1f)",
                    trade_id, effective_value, self._value_threshold)
        return False

    def execute_trade(self, trade_id: str, fitness_delta: float) -> bool:
        """Finalise a trade: record outcome and update reputation."""
        trade = self._trades.get(trade_id)
        if trade is None or trade.status != TradeStatus.ACCEPTED:
            return False

        trade.fitness_delta = fitness_delta
        trade.status = TradeStatus.COMPLETED if fitness_delta > 0 else TradeStatus.FAILED
        self._ledger.record_trade(trade.seller_id, trade.buyer_id, fitness_delta)
        logger.info("Trade %s executed: status=%s delta=%.2f",
                     trade_id, trade.status.value, fitness_delta)
        return True

    # -- queries ------------------------------------------------------------

    def get_trade(self, trade_id: str) -> Optional[Trade]:
        return self._trades.get(trade_id)

    def trade_history(self) -> List[Trade]:
        return list(self._trades.values())

    def stats(self) -> Dict[str, int]:
        """Quick summary: total, completed, failed, rejected."""
        counts: Dict[str, int] = {"total": len(self._trades)}
        for t in self._trades.values():
            counts[t.status.value] = counts.get(t.status.value, 0) + 1
        return counts
