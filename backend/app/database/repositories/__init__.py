"""
============================================
Repositories Package
============================================
Exposes generic base repository and concrete domain repositories
along with the Unit of Work.
============================================
"""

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
from app.database.repositories.base import BaseRepository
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
from app.database.repositories.learning_repositories import (
    CoachingSessionRepository,
    LearningHistoryRepository,
    LearningProfileRepository,
    ProgressReportRepository,
    RecommendationRepository,
    SkillAssessmentRepository,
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
from app.database.repositories.unit_of_work import AbstractUnitOfWork, SqlAlchemyUnitOfWork
from app.database.repositories.user_repository import UserRepository
from app.database.repositories.workspace_repository import WorkspaceRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "RoleRepository",
    "AuditLogRepository",
    "ChallengeRepository",
    "ChallengeFileRepository",
    "WorkspaceRepository",
    "ArtifactRepository",
    "AnalysisJobRepository",
    "AnalysisResultRepository",
    "PluginRepository",
    "IndicatorRepository",
    "EvidenceRepository",
    "ToolExecutionRepository",
    "AIJobRepository",
    "AIDecisionRepository",
    "AIReasoningRepository",
    "PromptHistoryRepository",
    "LLMUsageRepository",
    "ClassificationHistoryRepository",
    "ExecutionJobRepository",
    "ExecutionHistoryRepository",
    "ToolRegistryRepository",
    "ToolResultRepository",
    "ExecutionLogRepository",
    "ExecutionMetricRepository",
    "AgentSessionRepository",
    "AgentReasoningRepository",
    "AgentConfidenceRepository",
    "AgentHistoryRepository",
    "PlannerHistoryRepository",
    "JudgeDecisionRepository",
    "ReasoningSessionRepository",
    "ReasoningAttemptRepository",
    "FailureRecordRepository",
    "StrategyHistoryRepository",
    "ReflectionRecordRepository",
    "RetryHistoryRepository",
    "SuccessVerificationRepository",
    "MemoryRecordRepository",
    "MemoryVersionRepository",
    "EmbeddingModelRepository",
    "RetrievalHistoryRepository",
    "KnowledgeBaseRepository",
    "MemoryFeedbackRepository",
    "SolvedChallengeRepository",
    "SolutionHistoryRepository",
    "VerificationHistoryRepository",
    "WriteupRepository",
    "CompletionMetricRepository",
    "LearningProfileRepository",
    "SkillAssessmentRepository",
    "LearningHistoryRepository",
    "RecommendationRepository",
    "ProgressReportRepository",
    "CoachingSessionRepository",
    "AbstractUnitOfWork",
    "SqlAlchemyUnitOfWork",
]
