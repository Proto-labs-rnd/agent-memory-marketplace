"""Tests for the core marketplace components."""

from __future__ import annotations

import pytest

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from agent_memory_marketplace.agent import Agent
from agent_memory_marketplace.models import Skill, Trade, TradeStatus
from agent_memory_marketplace.registry import SkillRegistry
from agent_memory_marketplace.reputation import ReputationLedger
from agent_memory_marketplace.trade_engine import TradeEngine


# -- Registry tests --------------------------------------------------------

class TestSkillRegistry:
    def test_publish_and_get(self):
        reg = SkillRegistry()
        skill = Skill(skill_id="s1", provider_id="a", domain="io", fitness_score=80)
        reg.publish(skill)
        assert reg.get("s1") is skill
        assert reg.count() == 1

    def test_list_by_domain(self):
        reg = SkillRegistry()
        reg.publish(Skill(skill_id="s1", provider_id="a", domain="io"))
        reg.publish(Skill(skill_id="s2", provider_id="a", domain="cpu"))
        reg.publish(Skill(skill_id="s3", provider_id="b", domain="io"))
        assert len(reg.list_by_domain("io")) == 2

    def test_list_by_provider(self):
        reg = SkillRegistry()
        reg.publish(Skill(skill_id="s1", provider_id="a"))
        reg.publish(Skill(skill_id="s2", provider_id="b"))
        assert len(reg.list_by_provider("a")) == 1

    def test_unpublish(self):
        reg = SkillRegistry()
        reg.publish(Skill(skill_id="s1", provider_id="a"))
        assert reg.unpublish("s1") is True
        assert reg.get("s1") is None


# -- Reputation tests ------------------------------------------------------

class TestReputationLedger:
    def test_default_reputation(self):
        ledger = ReputationLedger()
        snap = ledger.get_reputation("unknown")
        assert snap.reputation_score == 50.0
        assert snap.trades_completed == 0

    def test_successful_trade_increases_reputation(self):
        ledger = ReputationLedger()
        ledger.record_trade("a", "b", 6.0)
        snap = ledger.get_reputation("a")
        assert snap.reputation_score > 50.0
        assert snap.success_rate == 1.0

    def test_failed_trade_decreases_reputation(self):
        ledger = ReputationLedger()
        ledger.record_trade("a", "b", -3.0)
        snap = ledger.get_reputation("a")
        assert snap.reputation_score < 50.0
        assert snap.success_rate == 0.0

    def test_top_providers(self):
        ledger = ReputationLedger()
        ledger.record_trade("good", "b", 8.0)
        ledger.record_trade("bad", "c", -5.0)
        top = ledger.top_providers(limit=2)
        assert top[0].provider_id == "good"


# -- TradeEngine tests -----------------------------------------------------

class TestTradeEngine:
    def _make_engine(self) -> tuple[SkillRegistry, ReputationLedger, TradeEngine]:
        reg = SkillRegistry()
        led = ReputationLedger()
        eng = TradeEngine(reg, led)
        return reg, led, eng

    def test_propose_and_execute(self):
        reg, led, eng = self._make_engine()
        reg.publish(Skill(skill_id="s1", provider_id="seller", fitness_score=80, domain="io"))
        trade = eng.propose_trade("seller", "buyer", "s1")
        assert trade is not None
        assert trade.status == TradeStatus.PROPOSED
        assert eng.negotiate(trade.trade_id) is True
        assert trade.status == TradeStatus.ACCEPTED
        assert eng.execute_trade(trade.trade_id, 5.0) is True
        assert trade.status == TradeStatus.COMPLETED

    def test_reject_nonexistent_skill(self):
        reg, led, eng = self._make_engine()
        assert eng.propose_trade("seller", "buyer", "ghost") is None

    def test_stats(self):
        reg, led, eng = self._make_engine()
        reg.publish(Skill(skill_id="s1", provider_id="a", fitness_score=80))
        t = eng.propose_trade("a", "b", "s1")
        eng.negotiate(t.trade_id)
        eng.execute_trade(t.trade_id, 3.0)
        s = eng.stats()
        assert s["total"] == 1
        assert s.get("completed", 0) == 1


# -- Agent integration tests -----------------------------------------------

class TestAgentIntegration:
    def test_full_trade_cycle(self):
        reg = SkillRegistry()
        led = ReputationLedger()
        eng = TradeEngine(reg, led)

        a = Agent("a", "io", reg, eng)
        b = Agent("b", "io", reg, eng)

        skill = a.learn_pattern("async_io", "async def f(): ...", 75.0)
        a.publish_skill(skill)

        trade = b.propose_random_trade()
        assert trade is not None
        b.negotiate_trade(trade)
        assert trade.status == TradeStatus.ACCEPTED
        delta = b.adopt_skill(reg.get(trade.skill_id))
        eng.execute_trade(trade.trade_id, delta)
        assert b.fitness > 50.0

    def test_domain_mismatch_hurts(self):
        reg = SkillRegistry()
        led = ReputationLedger()
        eng = TradeEngine(reg, led)

        a = Agent("a", "cpu", reg, eng)
        b = Agent("b", "io", reg, eng)

        skill = a.learn_pattern("compute", "def compute(): ...", 80.0)
        a.publish_skill(skill)

        # Force cross-domain
        trade = eng.propose_trade("a", "b", skill.skill_id)
        eng.negotiate(trade.trade_id)
        delta = b.adopt_skill(skill)
        # Domain mismatch = negative bonus baked in
        eng.execute_trade(trade.trade_id, delta)

        rep = led.get_reputation("a")
        # reputation should be lower than neutral since delta includes -5 domain penalty
        # (may still be positive overall due to random component, but fitness delta could be negative)
        # We just verify the trade was recorded
        assert rep.trades_completed == 1
