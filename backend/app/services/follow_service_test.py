from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.entities import Follow
from app.domain.errors import InvalidError, NotFoundError
from app.domain.pagination import PageQuery
from app.services.fakes import InMemoryFollowRepository, InMemoryUserRepository, new_user
from app.services.follow_service import FollowService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


class Environment:
    """テストごとに作る、サービスと偽の保存先、ユーザー3人の組"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.users = InMemoryUserRepository()
        self.follows = InMemoryFollowRepository()
        self.alice, self.bob, self.carol = (new_user(n, NOW) for n in ("a", "b", "c"))
        self.users.users.extend([self.alice, self.bob, self.carol])
        self.service = FollowService(self.follows, self.users)


@pytest.fixture
def env() -> Environment:
    """
    テスト用の環境を作る
    @param なし
    @return Environment: サービスと偽の保存先
    """

    return Environment()


def test_follow_creates_relation(env: Environment) -> None:
    """
    フォローすると関係が保存される
    @param env: Environment テスト環境
    @return None
    """

    env.service.follow(env.alice.id, env.bob.id, NOW)

    assert env.follows.follows == [Follow(env.alice.id, env.bob.id, NOW)]


def test_follow_twice_is_idempotent(env: Environment) -> None:
    """
    二重フォローしても関係は1つのまま(冪等)
    @param env: Environment テスト環境
    @return None
    """

    env.service.follow(env.alice.id, env.bob.id, NOW)
    env.service.follow(env.alice.id, env.bob.id, NOW + timedelta(hours=1))

    assert len(env.follows.follows) == 1
    assert env.follows.follows[0].created_at == NOW


def test_follow_self_is_rejected(env: Environment) -> None:
    """
    自分自身のフォローは InvalidError
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(InvalidError):
        env.service.follow(env.alice.id, env.alice.id, NOW)

    assert env.follows.follows == []


def test_follow_unknown_user_is_not_found(env: Environment) -> None:
    """
    存在しない相手のフォローは NotFoundError
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(NotFoundError):
        env.service.follow(env.alice.id, uuid4(), NOW)


def test_unfollow_removes_and_is_idempotent(env: Environment) -> None:
    """
    解除でき、フォローしていない相手の解除も例外にならない
    @param env: Environment テスト環境
    @return None
    """

    env.service.follow(env.alice.id, env.bob.id, NOW)

    env.service.unfollow(env.alice.id, env.bob.id)
    env.service.unfollow(env.alice.id, env.bob.id)
    env.service.unfollow(env.alice.id, uuid4())

    assert env.follows.follows == []


def test_list_following_and_followers_newest_first_with_cursor(env: Environment) -> None:
    """
    フォロー中・フォロワーが新しい順に返り、カーソルで続きが取れる
    @param env: Environment テスト環境
    @return None
    """

    env.service.follow(env.alice.id, env.bob.id, NOW)
    env.service.follow(env.alice.id, env.carol.id, NOW + timedelta(minutes=1))
    env.service.follow(env.bob.id, env.carol.id, NOW)

    first = env.service.list_following(env.alice.id, PageQuery(None, 1))
    second = env.service.list_following(env.alice.id, PageQuery(first.next_cursor, 1))
    followers = env.service.list_followers(env.carol.id, PageQuery(None, 10))

    assert [u.id for u in first.items] == [env.carol.id]
    assert [u.id for u in second.items] == [env.bob.id]
    assert second.next_cursor is None
    assert {u.id for u in followers.items} == {env.alice.id, env.bob.id}


def test_list_for_unknown_user_is_not_found(env: Environment) -> None:
    """
    存在しないユーザーの一覧は NotFoundError
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(NotFoundError):
        env.service.list_following(uuid4(), PageQuery(None, 1))
    with pytest.raises(NotFoundError):
        env.service.list_followers(uuid4(), PageQuery(None, 1))
