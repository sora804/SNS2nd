from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.config import DELETABLE_HOURS
from app.domain.errors import ExpiredError, ForbiddenError, InvalidError
from app.domain.policies import DeletionPolicy, DeletionTarget, FollowPolicy

CREATED = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
LIMIT = timedelta(hours=DELETABLE_HOURS)


def test_owner_can_delete_within_limit() -> None:
    """
    本人は24時間以内なら削除できる
    @param なし
    @return None
    """

    owner = uuid4()

    DeletionPolicy().ensure_deletable(
        DeletionTarget(owner, CREATED), owner, CREATED + timedelta(hours=1)
    )


def test_owner_can_delete_exactly_at_limit() -> None:
    """
    ちょうど24時間後(境界)は削除できる
    @param なし
    @return None
    """

    owner = uuid4()

    DeletionPolicy().ensure_deletable(DeletionTarget(owner, CREATED), owner, CREATED + LIMIT)


def test_owner_cannot_delete_after_limit() -> None:
    """
    24時間を1秒でも超えたら ExpiredError
    @param なし
    @return None
    """

    owner = uuid4()
    late = CREATED + LIMIT + timedelta(seconds=1)

    with pytest.raises(ExpiredError):
        DeletionPolicy().ensure_deletable(DeletionTarget(owner, CREATED), owner, late)


def test_other_user_cannot_delete() -> None:
    """
    本人以外は ForbiddenError
    @param なし
    @return None
    """

    with pytest.raises(ForbiddenError):
        DeletionPolicy().ensure_deletable(DeletionTarget(uuid4(), CREATED), uuid4(), CREATED)


def test_other_user_gets_forbidden_even_after_limit() -> None:
    """
    他人かつ24時間超でも、先に権限(Forbidden)を判定する
    @param なし
    @return None
    """

    late = CREATED + LIMIT + timedelta(hours=1)

    with pytest.raises(ForbiddenError):
        DeletionPolicy().ensure_deletable(DeletionTarget(uuid4(), CREATED), uuid4(), late)


def test_follow_policy_allows_other_user() -> None:
    """
    他のユーザーはフォローできる
    @param なし
    @return None
    """

    FollowPolicy().ensure_followable(uuid4(), uuid4())


def test_follow_policy_rejects_self() -> None:
    """
    自分自身のフォローは InvalidError
    @param なし
    @return None
    """

    user = uuid4()

    with pytest.raises(InvalidError):
        FollowPolicy().ensure_followable(user, user)
