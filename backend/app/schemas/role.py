"""
============================================
Role Schemas
============================================
Request and response models for Role entities.
============================================
"""

from pydantic import BaseModel, ConfigDict, Field


class RoleBase(BaseModel):
    """Shared attributes for roles."""

    name: str = Field(..., min_length=2, max_length=50, description="Role name e.g. student, admin")
    description: str | None = Field(None, max_length=255)


class RoleCreate(RoleBase):
    """Schema for creating a new role."""
    pass


class RoleResponse(RoleBase):
    """Public representation of a Role."""

    id: int

    model_config = ConfigDict(from_attributes=True)
