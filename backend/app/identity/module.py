"""Wires the identity context. Adapters and services get added here as features land."""

from app.identity.infra.http.handler import router
from app.shared.module import Module


def build() -> Module:
    # No /identity prefix: bc-map lists the routes as /auth/... and /workspaces.
    return Module(name="identity", router=router)
