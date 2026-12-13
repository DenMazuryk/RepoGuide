"""The contract every bounded context's module.py returns."""

from dataclasses import dataclass, field

from fastapi import APIRouter

from app.shared.events.bus import Event, Handler


@dataclass(frozen=True)
class Module:
    name: str
    router: APIRouter | None = None
    subscribers: list[tuple[type[Event], Handler]] = field(default_factory=list)
