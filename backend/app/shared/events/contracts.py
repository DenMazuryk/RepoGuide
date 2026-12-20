"""Payload classes of the events that cross bounded contexts.

They live in the shared kernel because the bus matches on the exact class and a context
may not import another context. Payloads only: IDs and plain values, no behaviour, no
domain objects. Catalogue: docs/domain/events.md.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.shared.events.bus import Event


@dataclass(frozen=True)
class RepositoryConnected(Event):
    """Sources connected a GitHub repository to a workspace; Indexing indexes its default branch."""

    repository_id: uuid.UUID
    workspace_id: uuid.UUID
    full_name: str
    default_branch: str
    connected_at: datetime
