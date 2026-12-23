from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.entities import Post
from app.domain.errors import NotFoundError
from app.services.fakes import InMemoryPostRepository, InMemoryReactionRepository
from app.services.reaction_service import ReactionService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def build() -> tuple[ReactionService, InMemoryReactionRepository, Post]:
    """
    サービス、偽のリアクション保存先、既存の投稿を作る
    @param なし
    @return tuple: サービス、リアクション保存先、投稿
    """

    posts, reactions = InMemoryPostRepository(), InMemoryReactionRepository()
    post = Post(uuid4(), uuid4(), "hi", NOW)
    posts.add(post)
    return ReactionService(posts, reactions), reactions, post


def test_set_reaction_saves() -> None:
    """
    リアクションを付けると保存される
    @param なし
    @return None
    """

    service, reactions, post = build()
    user = uuid4()

    service.set_reaction(user, post.id, NOW)

    assert [(r.user_id, r.post_id) for r in reactions.reactions] == [(user, post.id)]


def test_set_reaction_twice_stays_one() -> None:
    """
    同じ投稿に2回付けても1つのまま(冪等)
    @param なし
    @return None
    """

    service, reactions, post = build()
    user = uuid4()

    service.set_reaction(user, post.id, NOW)
    service.set_reaction(user, post.id, NOW)

    assert len(reactions.reactions) == 1


def test_set_reaction_unknown_or_deleted_post_is_not_found() -> None:
    """
    存在しない・削除済みの投稿には付けられない(NotFoundError)
    @param なし
    @return None
    """

    service, reactions, post = build()
    post.deleted_at = NOW

    with pytest.raises(NotFoundError):
        service.set_reaction(uuid4(), post.id, NOW)
    with pytest.raises(NotFoundError):
        service.set_reaction(uuid4(), uuid4(), NOW)

    assert reactions.reactions == []


def test_remove_reaction_and_idempotent() -> None:
    """
    外せる。付いていない場合も例外にならない
    @param なし
    @return None
    """

    service, reactions, post = build()
    user = uuid4()
    service.set_reaction(user, post.id, NOW)

    service.remove_reaction(user, post.id)
    service.remove_reaction(user, post.id)

    assert reactions.reactions == []
