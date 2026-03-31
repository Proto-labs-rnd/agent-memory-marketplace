"""Central skill registry — publish, discover, and query skills."""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from .models import Skill

logger = logging.getLogger(__name__)


class SkillRegistry:
    """In-memory skill catalog.

    Agents publish skills they've learned and discover skills from others.
    Supports querying by domain, provider, or listing everything.
    """

    def __init__(self) -> None:
        self._skills: Dict[str, Skill] = {}
        self._versions: Dict[str, List[Skill]] = {}

    # -- write operations ---------------------------------------------------

    def publish(self, skill: Skill) -> bool:
        """Register a skill. Returns ``True`` on success."""
        if skill.skill_id in self._skills:
            logger.warning("Skill %s already published — overwriting", skill.skill_id)

        self._skills[skill.skill_id] = skill
        self._versions.setdefault(skill.skill_id, []).append(skill)
        logger.info("Published skill %s (domain=%s, fitness=%.1f)",
                     skill.skill_id, skill.domain, skill.fitness_score)
        return True

    def unpublish(self, skill_id: str) -> bool:
        """Remove a skill from the registry."""
        if skill_id not in self._skills:
            return False
        del self._skills[skill_id]
        self._versions.pop(skill_id, None)
        logger.info("Unpublished skill %s", skill_id)
        return True

    # -- read operations ----------------------------------------------------

    def get(self, skill_id: str) -> Optional[Skill]:
        """Retrieve a single skill by ID."""
        return self._skills.get(skill_id)

    def list_by_domain(self, domain: str) -> List[Skill]:
        """Return all skills tagged with *domain*."""
        return [s for s in self._skills.values() if s.domain == domain]

    def list_by_provider(self, provider_id: str) -> List[Skill]:
        """Return all skills published by *provider_id*."""
        return [s for s in self._skills.values() if s.provider_id == provider_id]

    def list_all(self) -> List[Skill]:
        """Return every registered skill."""
        return list(self._skills.values())

    def count(self) -> int:
        """Number of registered skills."""
        return len(self._skills)
