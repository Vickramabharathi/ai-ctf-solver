"""
============================================
Application Configuration Module
============================================
Centralizes all application settings using Pydantic Settings.
Supports PostgreSQL (with fallback/test SQLite support),
JWT authentication settings, CORS, and Rate Limiting.
============================================
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and .env file.
    """

    # ---- Application ----
    APP_NAME: str = "CTF-Solver"
    APP_VERSION: str = "0.2.0"
    APP_ENV: str = "development"  # development | staging | production | testing
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"

    # ---- Server ----
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1
    RELOAD: bool = True

    # ---- Security & JWT ----
    SECRET_KEY: str = "change-me-to-a-random-64-char-string-for-production"  # noqa: S105
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # ---- Rate Limiting ----
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120

    # ---- Workspaces & File Storage ----
    WORKSPACE_ROOT: str = str(PROJECT_ROOT / "workspaces")
    MAX_UPLOAD_SIZE_BYTES: int = 100 * 1024 * 1024  # 100 MB
    MAX_EXTRACTION_SIZE_BYTES: int = 500 * 1024 * 1024  # 500 MB (Zip Bomb guard)
    MAX_EXTRACTION_FILES_COUNT: int = 1000  # Zip Bomb file count guard
    ALLOWED_UPLOAD_EXTENSIONS: list[str] = [
        # Archives
        "zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz",
        # Executables & Binaries
        "elf", "exe", "dll", "so", "bin", "out", "o", "dylib",
        # Forensics & Network
        "pcap", "pcapng", "cap", "raw", "img", "dd", "dmp",
        # Media & Documents
        "png", "jpg", "jpeg", "gif", "bmp", "svg", "webp",
        "pdf", "txt", "log", "doc", "docx", "csv", "xml", "json", "yaml", "yml",
        # Source & Scripts
        "py", "c", "cpp", "h", "hpp", "java", "sh", "bash", "ps1", "asm", "s", "go", "rs", "js", "html",
    ]

    # ---- Database (PostgreSQL) ----
    POSTGRES_USER: str = "ctfsolver"
    POSTGRES_PASSWORD: str = "ctfsolver_secret"  # noqa: S105
    POSTGRES_DB: str = "ctfsolver_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL_OVERRIDE: str | None = None

    @property
    def database_url(self) -> str:
        """
        Constructs the async database connection URL.
        If DATABASE_URL_OVERRIDE is provided (e.g. for testing SQLite), uses that.
        """
        if self.DATABASE_URL_OVERRIDE:
            return self.DATABASE_URL_OVERRIDE
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def database_url_sync(self) -> str:
        """
        Constructs the sync database URL (for Alembic migrations).
        """
        if self.DATABASE_URL_OVERRIDE:
            return self.DATABASE_URL_OVERRIDE.replace("+asyncpg", "").replace("+aiosqlite", "")
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ---- Redis ----
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    @property
    def redis_url(self) -> str:
        """Constructs the Redis connection URL."""
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # ---- LLM Providers ----
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-pro"
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_MODEL: str = "deepseek-chat"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"
    DEFAULT_LLM_PROVIDER: str = "openai"
    MOCK_LLM_MODE: bool = False

    # ---- Embeddings & ChromaDB (Phase 9) ----
    # sentence-transformers | openai | bge | e5 | nomic | deterministic
    EMBEDDING_PROVIDER: str = "sentence-transformers"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    VECTOR_DB_BACKEND: str = "chromadb"  # chromadb | local | pinecone | weaviate | milvus | qdrant
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    CHROMA_COLLECTION_NAME: str = "ctf_knowledge"
    MEMORY_DEFAULT_TTL_DAYS: int = 90
    MEMORY_DEDUP_SIMILARITY_THRESHOLD: float = 0.94
    MEMORY_MIN_QUALITY_SCORE: float = 0.25

    # ---- Docker Sandbox ----
    SANDBOX_TIMEOUT: int = 60
    SANDBOX_MEMORY_LIMIT: str = "512m"
    SANDBOX_CPU_LIMIT: float = 1.0

    # ---- Self-Correcting Reasoning & Retry Controller (Phase 8) ----
    REASONING_MAX_RETRIES: int = 3
    REASONING_PER_TOOL_TIMEOUT: int = 60
    REASONING_TOTAL_TIMEOUT_SECONDS: int = 300
    REASONING_BACKOFF_INITIAL_SECONDS: float = 0.25
    REASONING_BACKOFF_MULTIPLIER: float = 2.0
    REASONING_REQUIRE_HUMAN_APPROVAL_RISK_LEVELS: list[str] = ["HIGH", "CRITICAL"]

    # ---- Validation ----
    @field_validator("APP_ENV")
    @classmethod
    def validate_app_env(cls, v: str) -> str:
        allowed = {"development", "staging", "production", "testing"}
        if v not in allowed:
            raise ValueError(f"APP_ENV must be one of {allowed}, got '{v}'")
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {allowed}, got '{v}'")
        return v_upper

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
