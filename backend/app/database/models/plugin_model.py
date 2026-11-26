"""
============================================
PluginModel ORM Model
============================================
Maintains the catalog of registered static analysis plugins,
their versions, categories, and enable/disable states.
============================================
"""

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class PluginModel(Base, TimestampMixin):
    """
    PluginModel entity cataloging available analysis plugins.
    """

    __tablename__ = "plugins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(30), default="1.0.0", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(
        String(50), index=True, nullable=False
    )  # metadata, binary, ioc, crypto, forensics, general
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    author: Mapped[str] = mapped_column(String(100), default="CTF Solver Core", nullable=False)

    def __repr__(self) -> str:
        return f"<PluginModel(name='{self.name}', category='{self.category}', enabled={self.enabled})>"
