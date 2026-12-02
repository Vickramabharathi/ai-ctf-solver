"""
============================================
Database Models Package
============================================
Exposes all ORM models for easy imports and Alembic autogenerate discovery.
============================================
"""

from app.database.base import Base
from app.database.models.agent_confidence import AgentConfidence
from app.database.models.agent_history import AgentHistory
from app.database.models.agent_reasoning import AgentReasoning
from app.database.models.agent_session import AgentSession
from app.database.models.ai_decision import AIDecision
from app.database.models.ai_job import AIJob
from app.database.models.ai_reasoning import AIReasoning
from app.database.models.analysis_job import AnalysisJob
from app.database.models.analysis_result import AnalysisResult
from app.database.models.artifact import Artifact
from app.database.models.audit_log import AuditLog
from app.database.models.challenge import Challenge
from app.database.models.challenge_file import ChallengeFile
from app.database.models.classification_history import ClassificationHistory
from app.database.models.embedding_model_record import EmbeddingModelRecord
from app.database.models.evidence import Evidence
from app.database.models.execution_history import ExecutionHistory
from app.database.models.execution_job import ExecutionJob
from app.database.models.execution_log import ExecutionLog
from app.database.models.execution_metric import ExecutionMetric
from app.database.models.failure_record import FailureRecord
from app.database.models.indicator import Indicator
from app.database.models.judge_decision import JudgeDecision
from app.database.models.knowledge_feedback import KnowledgeBaseEntry, MemoryFeedback
from app.database.models.learning_entities import (
    CoachingSession,
    LearningHistory,
    LearningProfile,
    ProgressReport,
    Recommendation,
    SkillAssessment,
)
from app.database.models.llm_usage import LLMUsage
from app.database.models.memory_record import MemoryRecord
from app.database.models.memory_version import MemoryVersion
from app.database.models.planner_history import PlannerHistory
from app.database.models.plugin_model import PluginModel
from app.database.models.prompt_history import PromptHistory
from app.database.models.reasoning_attempt import ReasoningAttempt
from app.database.models.reasoning_session import ReasoningSession
from app.database.models.reflection_record import ReflectionRecord
from app.database.models.retrieval_history import RetrievalHistory
from app.database.models.retry_history import RetryHistory
from app.database.models.role import Role
from app.database.models.solved_challenge import SolvedChallenge
from app.database.models.solver_entities import (
    CompletionMetric,
    SolutionHistory,
    VerificationHistory,
    Writeup,
)
from app.database.models.strategy_history import StrategyHistory
from app.database.models.success_verification import SuccessVerification
from app.database.models.tool_execution import ToolExecution
from app.database.models.tool_registry_model import ToolRegistryModel
from app.database.models.tool_result import ToolResult
from app.database.models.user import User
from app.database.models.user_role import UserRole
from app.database.models.workspace import Workspace

__all__ = [
    "Base",
    "User",
    "Role",
    "UserRole",
    "AuditLog",
    "Challenge",
    "ChallengeFile",
    "Workspace",
    "Artifact",
    "AnalysisJob",
    "AnalysisResult",
    "PluginModel",
    "Indicator",
    "Evidence",
    "ToolExecution",
    "AIJob",
    "AIDecision",
    "AIReasoning",
    "PromptHistory",
    "LLMUsage",
    "ClassificationHistory",
    "ExecutionJob",
    "ExecutionHistory",
    "ToolRegistryModel",
    "ToolResult",
    "ExecutionLog",
    "ExecutionMetric",
    "AgentSession",
    "AgentReasoning",
    "AgentConfidence",
    "AgentHistory",
    "PlannerHistory",
    "JudgeDecision",
    "ReasoningSession",
    "ReasoningAttempt",
    "FailureRecord",
    "StrategyHistory",
    "ReflectionRecord",
    "RetryHistory",
    "SuccessVerification",
    "MemoryRecord",
    "MemoryVersion",
    "EmbeddingModelRecord",
    "RetrievalHistory",
    "KnowledgeBaseEntry",
    "MemoryFeedback",
    "SolvedChallenge",
    "SolutionHistory",
    "VerificationHistory",
    "Writeup",
    "CompletionMetric",
    "LearningProfile",
    "SkillAssessment",
    "LearningHistory",
    "Recommendation",
    "ProgressReport",
    "CoachingSession",
]
