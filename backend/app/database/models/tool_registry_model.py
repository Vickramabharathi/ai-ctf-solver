"""
============================================
ToolRegistryModel ORM Model
============================================
Database representation of registered security tools, allowed arguments,
risk policies, and sandbox images.
============================================
"""


from sqlalchemy import JSON, Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class ToolRegistryModel(Base, TimestampMixin):
    """
    ToolRegistryModel represents authorized cybersecurity tools in the platform.
    """

    __tablename__ = "tool_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), index=True, nullable=False)

    allowed_arguments: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    forbidden_arguments: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    required_files: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    output_parser: Mapped[str] = mapped_column(String(100), nullable=False)

    execution_timeout: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), default="LOW", nullable=False)
    docker_image: Mapped[str] = mapped_column(String(200), default="ctf-tool-sandbox:latest", nullable=False)
    network_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
