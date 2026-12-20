import uuid
from datetime import UTC, datetime

import pytest

from app.shared.errors import ValidationError
from app.sources.domain.errors import InvalidDefaultBranch, InvalidRepositoryFullName
from app.sources.domain.repository import (
    REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH,
    REPOSITORY_FULL_NAME_MAX_LENGTH,
    Repository,
    RepositoryDefaultBranch,
    RepositoryFullName,
)

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    "raw", ["octocat/hello-world", "a/b", "Org-1/repo.name_x", "  octocat/Hello-World  "]
)
def test_valid_full_name_is_trimmed_and_keeps_case(raw: str) -> None:
    assert RepositoryFullName(raw).value == raw.strip()


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "octocat",
        "octocat/",
        "/hello",
        "octo/cat/hello",
        "-octocat/hello",
        "octo cat/hello",
        "octocat/hel lo",
        "octocat/.",
        "octocat/..",
        "a" * 40 + "/repo",
        "octocat/" + "r" * 101,
    ],
)
def test_invalid_full_name_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidRepositoryFullName):
        RepositoryFullName(raw)


def test_longest_valid_full_name_fits_the_limit() -> None:
    longest = "o" * 39 + "/" + "r" * 100

    assert len(RepositoryFullName(longest).value) == REPOSITORY_FULL_NAME_MAX_LENGTH


def test_default_branch_is_trimmed() -> None:
    assert RepositoryDefaultBranch("  main ").value == "main"


@pytest.mark.parametrize("raw", ["", "  ", "feature branch", "main\tx"])
def test_invalid_default_branch_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidDefaultBranch):
        RepositoryDefaultBranch(raw)


def test_default_branch_length_limit() -> None:
    assert RepositoryDefaultBranch("b" * REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH)
    with pytest.raises(InvalidDefaultBranch):
        RepositoryDefaultBranch("b" * (REPOSITORY_DEFAULT_BRANCH_MAX_LENGTH + 1))


def test_invalid_values_are_validation_errors_with_codes() -> None:
    with pytest.raises(ValidationError) as name_error:
        RepositoryFullName("nope")
    with pytest.raises(ValidationError) as branch_error:
        RepositoryDefaultBranch("")

    assert name_error.value.code == "invalid_repository_full_name"
    assert branch_error.value.code == "invalid_default_branch"


def test_connect_builds_repository_with_new_id() -> None:
    workspace_id, user_id = uuid.uuid4(), uuid.uuid4()

    first = Repository.connect(workspace_id, " octocat/hello ", " main ", user_id, NOW)
    second = Repository.connect(workspace_id, "octocat/hello", "main", user_id, NOW)

    assert first.full_name == RepositoryFullName("octocat/hello")
    assert first.default_branch == RepositoryDefaultBranch("main")
    assert first.workspace_id == workspace_id
    assert first.connected_by == user_id
    assert first.connected_at == NOW
    assert first.id != second.id
