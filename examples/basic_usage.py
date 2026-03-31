"""Example: basic usage of the Agent Memory Marketplace."""

from agent_memory_marketplace.agent import Agent
from agent_memory_marketplace.registry import SkillRegistry
from agent_memory_marketplace.reputation import ReputationLedger
from agent_memory_marketplace.trade_engine import TradeEngine

# Set up the marketplace
registry = SkillRegistry()
ledger = ReputationLedger()
engine = TradeEngine(registry, ledger)

# Create two agents in the same domain
alice = Agent("alice", "data_pipeline", registry, engine)
bob = Agent("bob", "data_pipeline", registry, engine)

# Alice learns a skill from experience
skill = alice.learn_pattern(
    name="incremental_etl",
    genome="def etl_incremental(source, last_checkpoint): ...",
    achieved_fitness=82.0,
)
alice.publish_skill(skill)
print(f"Alice published: {skill.skill_id} (fitness={skill.fitness_score})")

# Bob discovers and trades for it
trade = bob.propose_random_trade()
if trade:
    accepted = bob.negotiate_trade(trade)
    if accepted:
        delta = bob.adopt_skill(registry.get(trade.skill_id))
        engine.execute_trade(trade.trade_id, delta)
        print(f"Bob fitness after trade: {bob.fitness:.1f} (delta={delta:.1f})")

# Check Alice's reputation
rep = ledger.get_reputation("alice")
print(f"Alice reputation: {rep.reputation_score} ({rep.trades_completed} trades)")
