from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.entities import Post, Reaction
from app.domain.errors import NotFoundError
from app.services.fakes import InMemoryReactionRepository, InMemoryUserRepository, new_user
from app.services.post_view_builder import PostViewBuilder

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def test_build_adds_author_count_and_my_reaction() -> None:
    """
    投稿者・リアクション数・閲覧者のリアクション済みが付く
    @param なし
    @return None
    """

    users, reactions = InMemoryUserRepository(), InMemoryReactionRepository()
    alice, bob = new_user("a", NOW), new_user("b", NOW)
    users.users.extend([alice, bob])
    liked, plain = Post(uuid4(), alice.id, "x", NOW), Post(uuid4(), bob.id, "y", NOW)
    reactions.add(Reaction(alice.id, liked.id, NOW))
    reactions.add(Reaction(bob.id, liked.id, NOW))

    views = PostViewBuilder(users, reactions).build([liked, plain], alice.id)

    assert [v.author for v in views] == [alice, bob]
    assert [(v.reaction_count, v.my_reaction) for v in views] == [(2, True), (0, False)]


def test_build_empty_returns_empty() -> None:
    """
    空の一覧は空を返す
    @param なし
    @return None
    """

    builder = PostViewBuilder(InMemoryUserRepository(), InMemoryReactionRepository())

    assert builder.build([], uuid4()) == []


def test_build_raises_not_found_when_author_missing() -> None:
    """
    投稿者が存在しなければ NotFoundError
    @param なし
    @return None
    """

    builder = PostViewBuilder(InMemoryUserRepository(), InMemoryReactionRepository())

    with pytest.raises(NotFoundError):
        builder.build([Post(uuid4(), uuid4(), "x", NOW)], uuid4())
