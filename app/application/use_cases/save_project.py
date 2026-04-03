"""SaveProject use case."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.application.bus.command_bus import Command
from app.domain.entities.project import Project
from app.infrastructure.persistence.repositories.project_repo import ProjectRepository


@dataclass(frozen=True)
class SaveProjectCommand(Command):
    """Command to persist a project."""

    project: Project = field(default_factory=lambda: Project(name="Unnamed"))


class SaveProjectUseCase:
    """Saves a Project to the repository.

    Args:
        repo: ProjectRepository instance.
    """

    def __init__(self, repo: ProjectRepository) -> None:
        self._repo = repo

    def execute(self, command: SaveProjectCommand) -> None:
        """Persist the project.

        Args:
            command: Command carrying the Project entity.
        """
        self._repo.save(command.project)
