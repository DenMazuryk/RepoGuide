import uuid
from datetime import UTC, datetime

import pytest

from app.identity.domain.errors import InvalidWorkspaceName
from app.identity.domain.workspace import WORKSPACE_NAME_MAX_LENGTH, Workspace, WorkspaceName
from app.shared.errors import ValidationError

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def test_name_is_trimmed() -> None:
    assert WorkspaceName("  Platform team  ").value == "Platform team"


@pytest.mark.parametrize("raw", ["", "   ", "\t\n"])
def test_blank_name_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidWorkspaceName):
        WorkspaceName(raw)


def test_name_at_max_length_is_accepted() -> None:
    assert len(WorkspaceName("a" * WORKSPACE_NAME_MAX_LENGTH).value) == WORKSPACE_NAME_MAX_LENGTH


def test_name_over_max_length_is_rejected() -> None:
    with pytest.raises(InvalidWorkspaceName):
        WorkspaceName("a" * (WORKSPACE_NAME_MAX_LENGTH + 1))


def test_length_is_checked_after_trimming() -> None:
    padded = " " + "a" * WORKSPACE_NAME_MAX_LENGTH + " "
    assert WorkspaceName(padded).value == "a" * WORKSPACE_NAME_MAX_LENGTH


def test_invalid_name_is_a_validation_error() -> None:
    with pytest.raises(ValidationError) as exc:
        WorkspaceName("")
    assert exc.value.code == "invalid_workspace_name"


def test_create_builds_workspace_with_new_id() -> None:
    owner_id = uuid.uuid4()

    first = Workspace.create(" Platform ", owner_id, NOW)
    second = Workspace.create("Platform", owner_id, NOW)

    assert first.name == WorkspaceName("Platform")
    assert first.owner_id == owner_id
    assert first.created_at == NOW
    assert isinstance(first.id, uuid.UUID)
    assert first.id != second.id


def test_create_rejects_invalid_name() -> None:
    with pytest.raises(InvalidWorkspaceName):
        Workspace.create("", uuid.uuid4(), NOW)
