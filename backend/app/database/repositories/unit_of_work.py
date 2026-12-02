"""
============================================
Unit of Work (UoW) Pattern
============================================
Coordinates atomic multi-repository business transactions across all modules.
============================================
"""

from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.repositories.agent_confidence_repository import AgentConfidenceRepository
from app.database.repositories.agent_history_repository import AgentHistoryRepository
from app.database.repositories.agent_reasoning_repository import AgentReasoningRepository
from app.database.repositories.agent_session_repository import AgentSessionRepository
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
from app.database.repositories.execution_history_repository import ExecutionHistoryRepository
from app.database.repositories.execution_job_repository import ExecutionJobRepository
from app.database.repositories.execution_log_repository import ExecutionLogRepository
from app.database.repositories.execution_metric_repository import ExecutionMetricRepository
from app.database.repositories.failure_record_repository import FailureRecordRepository
from app.database.repositories.indicator_repository import IndicatorRepository
from app.database.repositories.judge_decision_repository import JudgeDecisionRepository
from app.database.repositories.learning_repositories import (
    CoachingSessionRepository,
    LearningHistoryRepository,
    LearningProfileRepository,
    ProgressReportRepository,
    RecommendationRepository,
    SkillAssessmentRepository,
)
from app.database.repositories.llm_usage_repository import LLMUsageRepository
from app.database.repositories.memory_rag_repositories import (
    EmbeddingModelRepository,
    KnowledgeBaseRepository,
    MemoryFeedbackRepository,
    MemoryVersionRepository,
    RetrievalHistoryRepository,
)
from app.database.repositories.memory_record_repository import MemoryRecordRepository
from app.database.repositories.planner_history_repository import PlannerHistoryRepository
from app.database.repositories.plugin_repository import PluginRepository
from app.database.repositories.prompt_history_repository import PromptHistoryRepository
from app.database.repositories.reasoning_attempt_repository import ReasoningAttemptRepository
from app.database.repositories.reasoning_session_repository import ReasoningSessionRepository
from app.database.repositories.reflection_record_repository import ReflectionRecordRepository
from app.database.repositories.retry_verification_repository import (
    RetryHistoryRepository,
    SuccessVerificationRepository,
)
from app.database.repositories.role_repository import RoleRepository
from app.database.repositories.solver_repositories import (
    CompletionMetricRepository,
    SolutionHistoryRepository,
    SolvedChallengeRepository,
    VerificationHistoryRepository,
    WriteupRepository,
)
from app.database.repositories.strategy_history_repository import StrategyHistoryRepository
from app.database.repositories.tool_execution_repository import ToolExecutionRepository
from app.database.repositories.tool_registry_repository import ToolRegistryRepository
from app.database.repositories.tool_result_repository import ToolResultRepository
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
    execution_jobs: ExecutionJobRepository
    execution_history: ExecutionHistoryRepository
    tool_registry: ToolRegistryRepository
    tool_results: ToolResultRepository
    execution_logs: ExecutionLogRepository
    execution_metrics: ExecutionMetricRepository
    agent_sessions: AgentSessionRepository
    agent_reasoning: AgentReasoningRepository
    agent_confidence: AgentConfidenceRepository
    agent_history: AgentHistoryRepository
    planner_history: PlannerHistoryRepository
    judge_decisions: JudgeDecisionRepository
    reasoning_sessions: ReasoningSessionRepository
    reasoning_attempts: ReasoningAttemptRepository
    failure_records: FailureRecordRepository
    strategy_history: StrategyHistoryRepository
    reflection_records: ReflectionRecordRepository
    retry_history: RetryHistoryRepository
    success_verifications: SuccessVerificationRepository
    memory_records: MemoryRecordRepository
    memory_versions: MemoryVersionRepository
    embedding_models: EmbeddingModelRepository
    retrieval_history: RetrievalHistoryRepository
    knowledge_base: KnowledgeBaseRepository
    memory_feedback: MemoryFeedbackRepository
    solved_challenges: SolvedChallengeRepository
    solution_history: SolutionHistoryRepository
    verification_history: VerificationHistoryRepository
    writeups: WriteupRepository
    completion_metrics: CompletionMetricRepository
    learning_profiles: LearningProfileRepository
    skill_assessments: SkillAssessmentRepository
    learning_history: LearningHistoryRepository
    recommendations: RecommendationRepository
    progress_reports: ProgressReportRepository
    coaching_sessions: CoachingSessionRepository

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
        self.execution_jobs = ExecutionJobRepository(self._session)
        self.execution_history = ExecutionHistoryRepository(self._session)
        self.tool_registry = ToolRegistryRepository(self._session)
        self.tool_results = ToolResultRepository(self._session)
        self.execution_logs = ExecutionLogRepository(self._session)
        self.execution_metrics = ExecutionMetricRepository(self._session)
        self.agent_sessions = AgentSessionRepository(self._session)
        self.agent_reasoning = AgentReasoningRepository(self._session)
        self.agent_confidence = AgentConfidenceRepository(self._session)
        self.agent_history = AgentHistoryRepository(self._session)
        self.planner_history = PlannerHistoryRepository(self._session)
        self.judge_decisions = JudgeDecisionRepository(self._session)
        self.reasoning_sessions = ReasoningSessionRepository(self._session)
        self.reasoning_attempts = ReasoningAttemptRepository(self._session)
        self.failure_records = FailureRecordRepository(self._session)
        self.strategy_history = StrategyHistoryRepository(self._session)
        self.reflection_records = ReflectionRecordRepository(self._session)
        self.retry_history = RetryHistoryRepository(self._session)
        self.success_verifications = SuccessVerificationRepository(self._session)
        self.memory_records = MemoryRecordRepository(self._session)
        self.memory_versions = MemoryVersionRepository(self._session)
        self.embedding_models = EmbeddingModelRepository(self._session)
        self.retrieval_history = RetrievalHistoryRepository(self._session)
        self.knowledge_base = KnowledgeBaseRepository(self._session)
        self.memory_feedback = MemoryFeedbackRepository(self._session)
        self.solved_challenges = SolvedChallengeRepository(self._session)
        self.solution_history = SolutionHistoryRepository(self._session)
        self.verification_history = VerificationHistoryRepository(self._session)
        self.writeups = WriteupRepository(self._session)
        self.completion_metrics = CompletionMetricRepository(self._session)
        self.learning_profiles = LearningProfileRepository(self._session)
        self.skill_assessments = SkillAssessmentRepository(self._session)
        self.learning_history = LearningHistoryRepository(self._session)
        self.recommendations = RecommendationRepository(self._session)
        self.progress_reports = ProgressReportRepository(self._session)
        self.coaching_sessions = CoachingSessionRepository(self._session)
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
