from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.domain.entities import Follow, Post
from app.domain.pagination import PageQuery
from app.services.fakes import (
    InMemoryFollowRepository,
    InMemoryPostRepository,
    InMemoryReactionRepository,
    InMemoryUserRepository,
    new_user,
)
from app.services.post_view_builder import PostViewBuilder
from app.services.timeline_service import TimelineService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


class Environment:
    """me が bob をフォローし、carol はフォローしていない状況"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        users = InMemoryUserRepository()
        self.posts = InMemoryPostRepository()
        follows = InMemoryFollowRepository()
        self.me, self.bob, self.carol = (new_user(n, NOW) for n in ("me", "bob", "carol"))
        users.users.extend([self.me, self.bob, self.carol])
        follows.add(Follow(self.me.id, self.bob.id, NOW))
        builder = PostViewBuilder(users, InMemoryReactionRepository())
        self.service = TimelineService(self.posts, follows, builder)

    def post(self, author_id: UUID, body: str, minutes: int) -> Post:
        """
        投稿を保存する
        @param author_id: UUID 投稿者のID
        @param body: str 本文
        @param minutes: int 基準時刻からのずれ(分)
        @return Post: 保存した投稿
        """

        post = Post(uuid4(), author_id, body, NOW + timedelta(minutes=minutes))
        self.posts.add(post)
        return post


def test_timeline_shows_only_followed_users_posts_newest_first() -> None:
    """
    フォロー中の人の投稿だけが新しい順に並び、自分・フォローしていない人の投稿は出ない
    @param なし
    @return None
    """

    env = Environment()
    env.post(env.bob.id, "old", 0)
    env.post(env.bob.id, "new", 1)
    env.post(env.carol.id, "not-followed", 2)
    env.post(env.me.id, "mine", 3)

    page = env.service.get_timeline(env.me.id, PageQuery(None, 10))

    assert [v.post.body for v in page.items] == ["new", "old"]


def test_timeline_excludes_replies_and_deleted() -> None:
    """
    返信と削除済みの投稿は出ない
    @param なし
    @return None
    """

    env = Environment()
    parent = env.post(env.bob.id, "parent", 0)
    reply = env.post(env.bob.id, "reply", 1)
    reply.parent_id = parent.id
    deleted = env.post(env.bob.id, "deleted", 2)
    deleted.deleted_at = NOW

    page = env.service.get_timeline(env.me.id, PageQuery(None, 10))

    assert [v.post.body for v in page.items] == ["parent"]


def test_timeline_cursor_returns_next_page() -> None:
    """
    カーソルで続きが取れて、最後は next_cursor が None
    @param なし
    @return None
    """

    env = Environment()
    for i in range(3):
        env.post(env.bob.id, f"p{i}", i)

    first = env.service.get_timeline(env.me.id, PageQuery(None, 2))
    second = env.service.get_timeline(env.me.id, PageQuery(first.next_cursor, 2))

    assert [v.post.body for v in first.items] == ["p2", "p1"]
    assert [v.post.body for v in second.items] == ["p0"]
    assert second.next_cursor is None


def test_timeline_is_empty_when_following_nobody() -> None:
    """
    誰もフォローしていなければ空の一覧
    @param なし
    @return None
    """

    env = Environment()
    env.post(env.bob.id, "x", 0)

    page = env.service.get_timeline(env.carol.id, PageQuery(None, 10))

    assert page.items == []
    assert page.next_cursor is None
