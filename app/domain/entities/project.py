"""Project aggregate root."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class ProjectStatus(StrEnum):
    """Lifecycle status of a project."""

    CREATED = "created"
    PROCESSING = "processing"
    REVIEW = "review"
    EXPORTED = "exported"


class Project(BaseModel):
    """Top-level aggregate representing a single floor-plan conversion project.

    Attributes:
        id: Unique identifier.
        name: Human-readable project name.
        status: Current lifecycle status.
        source_image_id: ID of the associated SourceImage.
        plan_graph_id: ID of the associated PlanGraph (None until computed).
        created_at: Creation timestamp (UTC).
        updated_at: Last-modified timestamp (UTC).
    """

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    status: ProjectStatus = ProjectStatus.CREATED
    source_image_id: str | None = None
    plan_graph_id: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def with_status(self, status: ProjectStatus) -> Project:
        """Return a new Project with an updated status and timestamp."""
        return self.model_copy(
            update={"status": status, "updated_at": datetime.utcnow()}
        )

    def with_source_image(self, source_image_id: str) -> Project:
        """Return a new Project linked to a SourceImage."""
        return self.model_copy(
            update={"source_image_id": source_image_id, "updated_at": datetime.utcnow()}
        )

    def with_plan_graph(self, plan_graph_id: str) -> Project:
        """Return a new Project linked to a PlanGraph."""
        return self.model_copy(
            update={"plan_graph_id": plan_graph_id, "updated_at": datetime.utcnow()}
        )
