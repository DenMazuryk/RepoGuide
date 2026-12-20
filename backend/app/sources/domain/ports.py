"""Ports of the sources context. Adapters live in infra/."""

import uuid
from typing import Protocol

from app.sources.domain.repository import Repository


class RepositoryRepository(Protocol):
    """Persistence port for connected repositories."""

    async def add(self, repository: Repository) -> None:
        """Store a newly connected repository.

        Raises RepositoryAlreadyConnected if the workspace already has this full_name
        (compared case-insensitively, as GitHub does).
        """
        ...

    async def list_connected_by(self, user_id: uuid.UUID) -> list[Repository]:
        """Repositories the user connected, oldest first (connected_at, then id)."""
        ...
