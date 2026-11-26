"""
============================================
Unit of Work (UoW) Pattern
============================================
Coordinates atomic multi-repository business transactions:
users, roles, audit_logs, challenges, challenge_files, workspaces,
artifacts, static analysis, and multi-agent AI pipelines.
============================================
"""

from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.repositories.ai_decision_repository import AIDecisionRepository
from app.database.repositories.ai_job_repository import AIJobRepository
from app.database.repositories.ai_reasoning_repository import AIReasoningRepository
from app.database.repositories.analysis_job_repository import AnalysisJobRepository
from app.database.repositories.analysis_result_repository import AnalysisResultRepository
from app.database.repositories.artifact_repository import ArtifactRepository
from app.database.repositories.audit_repository import AuditLogRepository
from app.database.repositories.challenge_file_repository import ChallengeFileRepository
from app.database.repositories.challenge_repository import ChallengeRepository
from app.database.repositories.classification_history_repository import ClassificationHistoryRepository
from app.database.repositories.evidence_repository import EvidenceRepository
from app.database.repositories.indicator_repository import IndicatorRepository
from app.database.repositories.llm_usage_repository import LLMUsageRepository
from app.database.repositories.plugin_repository import PluginRepository
from app.database.repositories.prompt_history_repository import PromptHistoryRepository
from app.database.repositories.role_repository import RoleRepository
from app.database.repositories.tool_execution_repository import ToolExecutionRepository
from app.database.repositories.user_repository import UserRepository
from app.database.repositories.workspace_repository import WorkspaceRepository
from app.database.session import async_session_maker


class AbstractUnitOfWork(ABC):
    """Abstract interface defining the Unit of Work contracts."""

    users: UserRepository
    roles: RoleRepository
    audit_logs: AuditLogRepository
    challenges: ChallengeRepository
    challenge_files: ChallengeFileRepository
    workspaces: WorkspaceRepository
    artifacts: ArtifactRepository
    analysis_jobs: AnalysisJobRepository
    analysis_results: AnalysisResultRepository
    plugins: PluginRepository
    indicators: IndicatorRepository
    evidence: EvidenceRepository
    tool_executions: ToolExecutionRepository
    ai_jobs: AIJobRepository
    ai_decisions: AIDecisionRepository
    ai_reasoning: AIReasoningRepository
    prompt_history: PromptHistoryRepository
    llm_usage: LLMUsageRepository
    classification_history: ClassificationHistoryRepository

    async def __aenter__(self) -> "AbstractUnitOfWork":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()

    @abstractmethod
    async def commit(self) -> None:
        """Commits all pending database transactions."""
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> None:
        """Rolls back all pending database transactions."""
        raise NotImplementedError


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """
    Concrete SQLAlchemy implementation of the Unit of Work pattern.
    Provides atomic transactions across all system repositories.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession] | None = None):
        self._session_factory = session_factory or async_session_maker
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self._session = self._session_factory()
        self.users = UserRepository(self._session)
        self.roles = RoleRepository(self._session)
        self.audit_logs = AuditLogRepository(self._session)
        self.challenges = ChallengeRepository(self._session)
        self.challenge_files = ChallengeFileRepository(self._session)
        self.workspaces = WorkspaceRepository(self._session)
        self.artifacts = ArtifactRepository(self._session)
        self.analysis_jobs = AnalysisJobRepository(self._session)
        self.analysis_results = AnalysisResultRepository(self._session)
        self.plugins = PluginRepository(self._session)
        self.indicators = IndicatorRepository(self._session)
        self.evidence = EvidenceRepository(self._session)
        self.tool_executions = ToolExecutionRepository(self._session)
        self.ai_jobs = AIJobRepository(self._session)
        self.ai_decisions = AIDecisionRepository(self._session)
        self.ai_reasoning = AIReasoningRepository(self._session)
        self.prompt_history = PromptHistoryRepository(self._session)
        self.llm_usage = LLMUsageRepository(self._session)
        self.classification_history = ClassificationHistoryRepository(self._session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is not None:
                await self.rollback()
            else:
                await self.commit()
        finally:
            if self._session:
                await self._session.close()

    async def commit(self) -> None:
        if self._session:
            await self._session.commit()

    async def rollback(self) -> None:
        if self._session:
            await self._session.rollback()
