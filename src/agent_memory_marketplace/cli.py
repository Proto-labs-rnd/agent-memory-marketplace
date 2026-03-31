"""CLI entry point for the Agent Memory Marketplace."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from .agent import Agent
from .registry import SkillRegistry
from .reputation import ReputationLedger
from .trade_engine import TradeEngine


def _build_marketplace(value_threshold: float = 40.0):
    """Wire up the core components and return (registry, ledger, engine)."""
    registry = SkillRegistry()
    ledger = ReputationLedger()
    engine = TradeEngine(registry, ledger, value_threshold=value_threshold)
    return registry, ledger, engine


def run_demo() -> None:
    """Run the three built-in demonstration scenarios."""
    registry, ledger, engine = _build_marketplace()

    print("=" * 70)
    print("Agent Memory Marketplace — Demo")
    print("=" * 70)

    # -- Scenario 1: Basic Trade -------------------------------------------
    print("\n--- Scenario 1: Basic Trade ---\n")
    a = Agent("agent_a", "task_type_x", registry, engine)
    b = Agent("agent_b", "task_type_x", registry, engine)

    skill = a.learn_pattern("parallel_execution", "def run_parallel(tasks): ...", 75.0)
    a.publish_skill(skill)

    trade = b.propose_random_trade()
    if trade:
        b.negotiate_trade(trade)
        if trade.status.value == "accepted":
            delta = b.adopt_skill(registry.get(trade.skill_id))
            engine.execute_trade(trade.trade_id, delta)

    rep = ledger.get_reputation("agent_a")
    print(f"Agent A reputation: {rep.reputation_score}")
    print(f"Agent B fitness: {b.fitness:.1f}")

    # -- Scenario 2: Reputation Cascade ------------------------------------
    print("\n--- Scenario 2: Reputation Cascade ---\n")
    registry2, ledger2, engine2 = _build_marketplace()
    agents = {
        name: Agent(name, "io_bound", registry2, engine2)
        for name in ("agent_a", "agent_b", "agent_c")
    }

    skill_a = agents["agent_a"].learn_pattern("async_io", "async def fetch(): ...", 80.0)
    agents["agent_a"].publish_skill(skill_a)

    for buyer in ("agent_b", "agent_c"):
        t = agents[buyer].propose_random_trade()
        if t:
            agents[buyer].negotiate_trade(t)
            if t.status.value == "accepted":
                d = agents[buyer].adopt_skill(registry2.get(t.skill_id))
                engine2.execute_trade(t.trade_id, d)

    rep2 = ledger2.get_reputation("agent_a")
    print(f"Agent A reputation after 2 trades: {rep2.reputation_score}")

    # -- Scenario 3: Domain Mismatch ---------------------------------------
    print("\n--- Scenario 3: Domain Mismatch ---\n")
    registry3, ledger3, engine3 = _build_marketplace()
    ax = Agent("agent_x", "task_type_x", registry3, engine3)
    ay = Agent("agent_y", "task_type_y", registry3, engine3)

    skill_x = ax.learn_pattern("batch_processing", "def batch(items): ...", 85.0)
    ax.publish_skill(skill_x)

    # Force cross-domain trade
    t3 = engine3.propose_trade("agent_x", "agent_y", skill_x.skill_id)
    if t3:
        ay.negotiate_trade(t3)
        if t3.status.value == "accepted":
            d3 = ay.adopt_skill(skill_x)
            engine3.execute_trade(t3.trade_id, d3)

    rep3 = ledger3.get_reputation("agent_x")
    print(f"Agent X reputation after failed transfer: {rep3.reputation_score}")

    print("\n" + "=" * 70)
    print("Demo complete")
    print("=" * 70)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="agent-marketplace",
        description="Agent Memory Marketplace — trade skills between autonomous agents",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("demo", help="Run the three built-in demo scenarios")

    stats_parser = sub.add_parser("stats", help="Print marketplace stats from a demo run")
    stats_parser.add_argument("--json", action="store_true", help="Output as JSON")

    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.command == "demo" or args.command is None:
        run_demo()
    elif args.command == "stats":
        run_demo()
        # After demo, print stats
        _, ledger, engine = _build_marketplace()
        s = engine.stats()
        if args.json:
            print(json.dumps(s, indent=2))
        else:
            for k, v in s.items():
                print(f"  {k}: {v}")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
