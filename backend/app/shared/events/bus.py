"""In-memory pub/sub. The only channel between bounded contexts.

Events are lost on restart; swap for a durable queue when indexing needs it (ADR 0002).
"""

from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Event:
    """Base for domain events. Subclass as a frozen dataclass named in the past tense."""


Handler = Callable[[Any], Awaitable[None]]
Publish = Callable[[Event], Awaitable[None]]
"""What a use case receives to publish events: `bus.publish` in production, a recorder in tests."""


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type[Event], list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: type[Event], handler: Handler) -> None:
        self._handlers[event_type].append(handler)

    async def publish(self, event: Event) -> None:
        for handler in list(self._handlers[type(event)]):
            await handler(event)

    def clear(self) -> None:
        self._handlers.clear()


bus = EventBus()
