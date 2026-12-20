"""Wires the sources context. Adapters and services get added here as features land."""

from app.shared.module import Module
from app.sources.infra.http.handler import router


def build() -> Module:
    # No /sources prefix: bc-map lists the routes as /repositories, /notion/pages, /webhooks/github.
    return Module(name="sources", router=router)
