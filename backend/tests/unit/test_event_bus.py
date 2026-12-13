from dataclasses import dataclass

from app.shared.events.bus import Event, EventBus


@dataclass(frozen=True)
class SomethingHappened(Event):
    value: int


async def test_published_event_reaches_subscriber() -> None:
    bus = EventBus()
    received: list[SomethingHappened] = []

    async def handler(event: SomethingHappened) -> None:
        received.append(event)

    bus.subscribe(SomethingHappened, handler)
    await bus.publish(SomethingHappened(value=1))

    assert received == [SomethingHappened(value=1)]


async def test_event_without_subscribers_is_ignored() -> None:
    await EventBus().publish(SomethingHappened(value=1))
