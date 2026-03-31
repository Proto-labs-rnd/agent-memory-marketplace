"""Agent — learns skills, publishes, discovers, and trades."""

from __future__ import annotations

import logging
import random
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .models import Skill, Trade
from .registry import SkillRegistry
from .trade_engine import TradeEngine

logger = logging.getLogger(__name__)


class Agent:
    """An autonomous agent that participates in the skill marketplace.

    Each agent has a *domain* that biases which skills it produces and
    how beneficial adopted skills are. The core loop is::

        learn → publish → discover → negotiate → adopt → repeat
    """

    def __init__(
        self,
        agent_id: str,
        domain: str,
        registry: SkillRegistry,
        engine: TradeEngine,
        baseline_fitness: float = 50.0,
    ) -> None:
        self.agent_id = agent_id
        self.domain = domain
        self._registry = registry
        self._engine = engine

        self.local_skills: Dict[str, Skill] = {}
        self.fitness: float = baseline_fitness
        self._learned_count: int = 0

    # -- learning & publishing ---------------------------------------------

    def learn_pattern(
        self,
        name: str,
        genome: str,
        achieved_fitness: float,
    ) -> Skill:
        """Create a new skill from a learned pattern."""
        self._learned_count += 1
        skill = Skill(
            skill_id=f"{self.agent_id}_{name}_{self._learned_count}",
            provider_id=self.agent_id,
            version=1,
            genome=genome,
            fitness_score=achieved_fitness,
            domain=self.domain,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        logger.info("Agent %s learned %s (fitness=%.1f)", self.agent_id, name, achieved_fitness)
        return skill

    def publish_skill(self, skill: Skill) -> bool:
        """Publish a skill to the shared registry."""
        ok = self._registry.publish(skill)
        if ok:
            self.local_skills[skill.skill_id] = skill
        return ok

    # -- discovery & trading ------------------------------------------------

    def discover_candidates(self) -> List[Skill]:
        """Find publishable skills from other agents in the same domain."""
        return [
            s for s in self._registry.list_by_domain(self.domain)
            if s.provider_id != self.agent_id and s.skill_id not in self.local_skills
        ]

    def propose_random_trade(self) -> Optional[Trade]:
        """Pick a random candidate and propose a trade."""
        candidates = self.discover_candidates()
        if not candidates:
            logger.debug("Agent %s: no candidates to trade", self.agent_id)
            return None
        skill = random.choice(candidates)
        return self._engine.propose_trade(skill.provider_id, self.agent_id, skill.skill_id)

    def negotiate_trade(self, trade: Trade, willingness: float = 1.0) -> bool:
        """Negotiate a proposed trade."""
        return self._engine.negotiate(trade.trade_id, willingness)

    def adopt_skill(self, skill: Skill) -> float:
        """Adopt a traded skill and measure the fitness impact.

        Returns the fitness delta (positive = improvement).
        """
        domain_bonus = 5.0 if skill.domain == self.domain else -5.0
        delta = random.uniform(0.5, 1.5) * (skill.fitness_score / 50.0) + domain_bonus
        self.local_skills[skill.skill_id] = skill
        self.fitness = min(100.0, self.fitness + delta)
        logger.info("Agent %s adopted %s: delta=%.2f fitness=%.1f",
                     self.agent_id, skill.skill_id, delta, self.fitness)
        return delta

    # -- summary ------------------------------------------------------------

    def summary(self) -> Dict[str, object]:
        """Return a JSON-serialisable summary of this agent's state."""
        return {
            "agent_id": self.agent_id,
            "domain": self.domain,
            "fitness": round(self.fitness, 2),
            "skills_owned": len(self.local_skills),
            "skills_learned": self._learned_count,
        }
