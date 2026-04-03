"""Generic repository base."""

from __future__ import annotations

from typing import Generic, TypeVar

T = TypeVar("T")


class Repository(Generic[T]):
    """Abstract CRUD repository.

    Subclasses must implement all methods.
    """

    def get(self, entity_id: str) -> T | None:
        """Retrieve an entity by ID, or None if not found."""
        raise NotImplementedError

    def save(self, entity: T) -> None:
        """Insert or replace an entity."""
        raise NotImplementedError

    def list_all(self) -> list[T]:
        """Return all entities."""
        raise NotImplementedError

    def delete(self, entity_id: str) -> None:
        """Delete an entity by ID."""
        raise NotImplementedError
