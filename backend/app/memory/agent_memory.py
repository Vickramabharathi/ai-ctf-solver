"""
============================================
Agent Memory Store
============================================
Persists and retrieves per-agent experiential memory (reasoning, mistakes,
confidence, successful approaches, and recommended tools) backed by AgentHistory.
============================================
"""

from typing import Any

from app.database.repositories.unit_of_work import AbstractUnitOfWork


class AgentMemoryStore:
    """Manages experiential learning memory for specialist agents."""

    def __init__(self, uow: AbstractUnitOfWork | None = None):
        self.uow = uow
        self._ephemeral_cache: dict[str, list[dict[str, Any]]] = {}

    async def load_agent_memory(self, agent_name: str, limit: int = 5) -> list[dict[str, Any]]:
        """Retrieves recent memory records for a specific specialist agent."""
        if self.uow:
            records = await self.uow.agent_history.get_by_agent_name(agent_name, limit=limit)
            return [
                {
                    "challenge_id": r.challenge_id,
                    "reasoning_summary": r.reasoning_summary,
                    "mistakes_noted": r.mistakes_noted,
                    "confidence": r.confidence,
                    "successful_approaches": r.successful_approaches,
                    "recommended_tools": r.recommended_tools,
                }
                for r in records
            ]
        return list(self._ephemeral_cache.get(agent_name, []))[-limit:]

    async def save_agent_memory(
        self,
        session_id: int | None,
        challenge_id: int,
        agent_name: str,
        reasoning_summary: str,
        confidence: float,
        successful_approaches: list[str],
        recommended_tools: list[str],
        mistakes_noted: list[str] | None = None,
    ) -> None:
        """Persists an experiential memory entry for an agent."""
        mistakes = mistakes_noted or []
        if self.uow and session_id is not None:
            await self.uow.agent_history.create(
                session_id=session_id,
                challenge_id=challenge_id,
                agent_name=agent_name,
                reasoning_summary=reasoning_summary,
                mistakes_noted=mistakes,
                confidence=confidence,
                successful_approaches=successful_approaches,
                recommended_tools=recommended_tools,
            )
        else:
            entries = self._ephemeral_cache.setdefault(agent_name, [])
            entries.append(
                {
                    "challenge_id": challenge_id,
                    "reasoning_summary": reasoning_summary,
                    "mistakes_noted": mistakes,
                    "confidence": confidence,
                    "successful_approaches": successful_approaches,
                    "recommended_tools": recommended_tools,
                }
            )
