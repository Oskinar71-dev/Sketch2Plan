"""In-process event bus for domain event publishing and subscribing."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Callable

from app.domain.events.base import DomainEvent

logger = logging.getLogger(__name__)


class EventBus:
    """Simple synchronous in-process event bus.

    Subscribers receive events synchronously in the order they subscribed.
    Thread-safety for Qt (QMetaObject.invokeMethod) is handled by the
    ViewModel layer, not here.
    """

    def __init__(self) -> None:
        self._handlers: dict[type[DomainEvent], list[Callable[[DomainEvent], None]]] = (
            defaultdict(list)
        )

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        """Register a handler for a specific event type.

        Args:
            event_type: The DomainEvent subclass to listen for.
            handler:    Callable receiving one DomainEvent argument.
        """
        self._handlers[event_type].append(handler)

    def unsubscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        """Remove a previously registered handler."""
        handlers = self._handlers.get(event_type, [])
        try:
            handlers.remove(handler)
        except ValueError:
            pass

    def publish(self, event: DomainEvent) -> None:
        """Dispatch *event* to all registered handlers.

        Exceptions raised by handlers are logged but do not prevent
        other handlers from running.

        Args:
            event: The event to publish.
        """
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            try:
                handler(event)
            except Exception:  # noqa: BLE001
                logger.exception(
                    "EventBus handler %s raised for event %s",
                    handler,
                    type(event).__name__,
                )
