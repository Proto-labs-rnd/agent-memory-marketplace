# Agent Memory Marketplace

A peer-to-peer marketplace where autonomous agents trade learned skills and patterns with reputation-based trust.

## Why?

Multi-agent systems today share capabilities through static skill libraries or manual configuration. What if agents could **learn** from experience, **publish** what works, and **trade** skills peer-to-peer — with reputation keeping quality honest?

This is a working prototype that proves:
- **Fitness transfer is real** — domain-matched skills improve the buyer (±5–7%).
- **Reputation cascades** — good providers attract more buyers organically.
- **Domain mismatch is catastrophic** — cross-domain trades hurt both fitness and reputation.
- **Market dynamics emerge from simple rules** — no top-down incentives needed.

## Architecture

```
┌─────────┐    publish     ┌───────────────┐   discover   ┌─────────┐
│ Agent A │ ──────────────► │ SkillRegistry │ ◄──────────── │ Agent B │
│ (seller)│                └───────────────┘              │ (buyer) │
└────┬────┘                       ▲                       └────┬────┘
     │                            │                            │
     │    ┌──────────────┐        │        ┌──────────────┐    │
     └───►│ TradeEngine  │◄───────┘        │ Reputation   │◄───┘
          │ propose()    │                  │ Ledger       │
          │ negotiate()  │─────────────────►│ record()     │
          │ execute()    │                  └──────────────┘
          └──────────────┘
```

### Components

| Component | Purpose |
|-----------|---------|
| `SkillRegistry` | Publish, discover, and query skills |
| `TradeEngine` | Propose → negotiate → execute trade lifecycle |
| `ReputationLedger` | Track provider trust from trade outcomes |
| `Agent` | Learn patterns, publish skills, discover & trade |

## Install

```bash
pip install -e .
```

Requires Python 3.10+.

## Quick Start

```python
from agent_memory_marketplace import SkillRegistry, ReputationLedger, TradeEngine, Agent

registry = SkillRegistry()
ledger = ReputationLedger()
engine = TradeEngine(registry, ledger)

alice = Agent("alice", "data_pipeline", registry, engine)
bob = Agent("bob", "data_pipeline", registry, engine)

# Alice learns and publishes
skill = alice.learn_pattern("incremental_etl", "def etl_inc(src): ...", 82.0)
alice.publish_skill(skill)

# Bob discovers, negotiates, adopts
trade = bob.propose_random_trade()
bob.negotiate_trade(trade)
delta = bob.adopt_skill(registry.get(trade.skill_id))
engine.execute_trade(trade.trade_id, delta)

print(f"Bob fitness: {bob.fitness:.1f}")
print(f"Alice reputation: {ledger.get_reputation('alice').reputation_score}")
```

## CLI

```bash
# Run built-in demo (3 scenarios)
agent-marketplace demo

# With debug logging
agent-marketplace -v demo
```

## Tests

```bash
pip install pytest
pytest tests/ -v
```

Expected: 12 tests, all passing.

## Key Insights (from prototype validation)

1. **Skill transfer improves fitness** when domain-matched (+5–7%).
2. **Reputation is a double-edged sword** — success builds trust, failure crashes it (86 → 44).
3. **Domain mismatch is catastrophic** — wrong-domain skills actively hurt.
4. **Market behavior emerges** — cascades, risk avoidance, and selective adoption appear without explicit incentives.

## What This Is Not

- Not a blockchain or crypto project.
- Not tied to any specific agent framework.
- Not production infrastructure (yet) — it's a validated research prototype.

## Extensions Worth Exploring

- Wire to real agent negotiation protocols (ANP, A2A)
- Distributed registry (mDNS / gossip instead of in-memory)
- Skill versioning and mutation (evolutionary skills)
- Pricing and budgets (economic incentives)
- Skill decay and revalidation (anti-rot)

## License

MIT
