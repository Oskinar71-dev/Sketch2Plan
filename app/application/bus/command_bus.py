"""Command bus — dispatches typed Command objects to registered handlers."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable
from uuid import uuid4

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Command:
    """Base class for all application commands.

    Commands are fire-and-forget; results come back via the EventBus.
    """

    command_id: str = field(default_factory=lambda: str(uuid4()))


class CommandBus:
    """Dispatches Command instances to their registered handler.

    Each command type may have exactly one handler.
    """

    def __init__(self) -> None:
        self._handlers: dict[type[Command], Callable[[Command], None]] = {}

    def register(
        self,
        command_type: type[Command],
        handler: Callable[[Command], None],
    ) -> None:
        """Register a handler for a command type.

        Args:
            command_type: The Command subclass to handle.
            handler:      Callable receiving one Command argument.

        Raises:
            ValueError: If a handler is already registered for this type.
        """
        if command_type in self._handlers:
            raise ValueError(
                f"A handler is already registered for {command_type.__name__}."
            )
        self._handlers[command_type] = handler

    def dispatch(self, command: Command) -> None:
        """Dispatch *command* to its registered handler.

        Args:
            command: The command to dispatch.

        Raises:
            KeyError: If no handler is registered for this command type.
        """
        handler = self._handlers.get(type(command))
        if handler is None:
            raise KeyError(
                f"No handler registered for command type {type(command).__name__}."
            )
        handler(command)
