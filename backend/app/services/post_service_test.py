from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.config import DELETABLE_HOURS, PAGE_LIMIT_MAX, POST_BODY_MAX_LENGTH
from app.domain.entities import Photo, Post, Reaction, User
from app.domain.errors import ExpiredError, ForbiddenError, InvalidError, NotFoundError
from app.domain.pagination import PageQuery
from app.services.fakes import (
    InMemoryPhotoRepository,
    InMemoryPostRepository,
    InMemoryReactionRepository,
    InMemoryUserRepository,
)
from app.services.post_service import PostDependencies, PostInput, PostService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


class Environment:
    """テストごとに作る、サービスと偽の保存先、投稿者2人の組"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.users = InMemoryUserRepository()
        self.posts = InMemoryPostRepository()
        self.photos = InMemoryPhotoRepository()
        self.reactions = InMemoryReactionRepository()
        self.alice = User(id=uuid4(), google_sub="a", display_name="Alice", created_at=NOW)
        self.bob = User(id=uuid4(), google_sub="b", display_name="Bob", created_at=NOW)
        self.users.users.extend([self.alice, self.bob])
        self.service = PostService(
            PostDependencies(self.posts, self.users, self.photos, self.reactions)
        )


@pytest.fixture
def env() -> Environment:
    """
    テスト用の環境を作る
    @param なし
    @return Environment: サービスと偽の保存先
    """

    return Environment()


def test_create_post_saves_and_returns_post_with_author(env: Environment) -> None:
    """
    本文のみで投稿でき、投稿者つきで返る
    @param env: Environment テスト環境
    @return None
    """

    view = env.service.create_post(env.alice.id, PostInput("hello"), NOW)

    assert view.post.body == "hello"
    assert view.post.created_at == NOW
    assert view.author == env.alice
    assert env.posts.posts == [view.post]


def test_create_post_trims_body(env: Environment) -> None:
    """
    本文の前後の空白は取り除かれる
    @param env: Environment テスト環境
    @return None
    """

    view = env.service.create_post(env.alice.id, PostInput("  hi \n"), NOW)

    assert view.post.body == "hi"


@pytest.mark.parametrize("body", ["", "   ", "\n"])
def test_create_post_rejects_empty_body(env: Environment, body: str) -> None:
    """
    空の本文は InvalidError で、保存されない
    @param env: Environment テスト環境
    @param body: str 空とみなす本文
    @return None
    """

    with pytest.raises(InvalidError):
        env.service.create_post(env.alice.id, PostInput(body), NOW)

    assert env.posts.posts == []


def test_create_post_body_length_boundary(env: Environment) -> None:
    """
    上限ちょうどは受け付け、1文字超えると InvalidError(境界)
    @param env: Environment テスト環境
    @return None
    """

    env.service.create_post(env.alice.id, PostInput("a" * POST_BODY_MAX_LENGTH), NOW)

    with pytest.raises(InvalidError):
        env.service.create_post(env.alice.id, PostInput("a" * (POST_BODY_MAX_LENGTH + 1)), NOW)


def test_create_post_rejects_unknown_author(env: Environment) -> None:
    """
    存在しないユーザーは投稿できない(NotFoundError)
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(NotFoundError):
        env.service.create_post(uuid4(), PostInput("hi"), NOW)


def test_get_post_returns_post_with_author(env: Environment) -> None:
    """
    投稿を取得でき、投稿者がつく
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.bob.id, PostInput("hi"), NOW)

    assert env.service.get_post(created.post.id, env.alice.id) == created


def test_get_post_raises_not_found_for_unknown_and_deleted(env: Environment) -> None:
    """
    存在しない投稿・削除済みの投稿は NotFoundError
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.alice.id, PostInput("hi"), NOW)
    env.service.delete_post(created.post.id, env.alice.id, NOW)

    with pytest.raises(NotFoundError):
        env.service.get_post(created.post.id, env.alice.id)
    with pytest.raises(NotFoundError):
        env.service.get_post(uuid4(), env.alice.id)


def test_delete_post_by_author_within_limit_marks_deleted(env: Environment) -> None:
    """
    本人は24時間以内なら削除でき、論理削除(deleted_at)になる
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.alice.id, PostInput("hi"), NOW)
    later = NOW + timedelta(hours=DELETABLE_HOURS)

    env.service.delete_post(created.post.id, env.alice.id, later)

    assert env.posts.posts[0].deleted_at == later


def test_delete_post_rejects_after_24_hours(env: Environment) -> None:
    """
    24時間を超えた削除は ExpiredError で、削除されない
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.alice.id, PostInput("hi"), NOW)
    late = NOW + timedelta(hours=DELETABLE_HOURS, seconds=1)

    with pytest.raises(ExpiredError):
        env.service.delete_post(created.post.id, env.alice.id, late)

    assert env.posts.posts[0].deleted_at is None


def test_delete_post_rejects_other_user(env: Environment) -> None:
    """
    他人の投稿は削除できない(ForbiddenError)
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.alice.id, PostInput("hi"), NOW)

    with pytest.raises(ForbiddenError):
        env.service.delete_post(created.post.id, env.bob.id, NOW)

    assert env.posts.posts[0].deleted_at is None


def test_delete_post_raises_not_found_for_unknown_and_already_deleted(env: Environment) -> None:
    """
    存在しない・削除済みの投稿の削除は NotFoundError
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.alice.id, PostInput("hi"), NOW)
    env.service.delete_post(created.post.id, env.alice.id, NOW)

    with pytest.raises(NotFoundError):
        env.service.delete_post(created.post.id, env.alice.id, NOW)
    with pytest.raises(NotFoundError):
        env.service.delete_post(uuid4(), env.alice.id, NOW)


def add_posts(env: Environment, count: int) -> list[Post]:
    """
    aliceの投稿を1分ずつずらして作る
    @param env: Environment テスト環境
    @param count: int 件数
    @return list[Post]: 作った投稿(古い順)
    """

    for i in range(count):
        env.service.create_post(env.alice.id, PostInput(f"p{i}"), NOW + timedelta(minutes=i))
    return list(env.posts.posts)


def test_list_user_posts_returns_newest_first_with_cursor(env: Environment) -> None:
    """
    新しい順に limit 件返り、続きがあれば next_cursor が付く。カーソルで続きが取れる
    @param env: Environment テスト環境
    @return None
    """

    add_posts(env, 5)

    first = env.service.list_user_posts(env.alice.id, PageQuery(None, 2), env.alice.id)
    second = env.service.list_user_posts(
        env.alice.id, PageQuery(first.next_cursor, 2), env.alice.id
    )
    third = env.service.list_user_posts(
        env.alice.id, PageQuery(second.next_cursor, 2), env.alice.id
    )

    assert [v.post.body for v in first.items] == ["p4", "p3"]
    assert [v.post.body for v in second.items] == ["p2", "p1"]
    assert [v.post.body for v in third.items] == ["p0"]
    assert third.next_cursor is None


def test_list_user_posts_excludes_deleted_replies_and_other_users(env: Environment) -> None:
    """
    削除済み・返信・他人の投稿は一覧に出ない
    @param env: Environment テスト環境
    @return None
    """

    posts = add_posts(env, 2)
    env.service.delete_post(posts[0].id, env.alice.id, NOW)
    env.posts.add(Post(uuid4(), env.alice.id, "reply", NOW, parent_id=posts[1].id))
    env.service.create_post(env.bob.id, PostInput("bob"), NOW)

    page = env.service.list_user_posts(env.alice.id, PageQuery(None, PAGE_LIMIT_MAX), env.alice.id)

    assert [v.post.body for v in page.items] == ["p1"]


def test_list_user_posts_clamps_limit(env: Environment) -> None:
    """
    limit が上限を超えても上限件数に丸められ、0以下でも1件は返る
    @param env: Environment テスト環境
    @return None
    """

    add_posts(env, PAGE_LIMIT_MAX + 1)

    over = env.service.list_user_posts(
        env.alice.id, PageQuery(None, PAGE_LIMIT_MAX * 10), env.alice.id
    )
    zero = env.service.list_user_posts(env.alice.id, PageQuery(None, 0), env.alice.id)

    assert len(over.items) == PAGE_LIMIT_MAX
    assert over.next_cursor is not None
    assert len(zero.items) == 1


def test_list_user_posts_raises_not_found_for_unknown_user(env: Environment) -> None:
    """
    存在しないユーザーの一覧は NotFoundError
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(NotFoundError):
        env.service.list_user_posts(uuid4(), PageQuery(None, 1), env.alice.id)


def add_photo(env: Environment, owner: User) -> Photo:
    """
    写真の情報を保存しておく
    @param env: Environment テスト環境
    @param owner: User 写真の持ち主
    @return Photo: 保存した写真
    """

    photo = Photo(uuid4(), owner.id, "a.jpg", "image/jpeg", NOW)
    env.photos.add(photo)
    return photo


def test_create_post_attaches_own_photo(env: Environment) -> None:
    """
    自分の写真を添付して投稿できる
    @param env: Environment テスト環境
    @return None
    """

    photo = add_photo(env, env.alice)

    view = env.service.create_post(env.alice.id, PostInput("hi", photo.id), NOW)

    assert view.post.photo_id == photo.id


def test_create_post_rejects_unknown_photo(env: Environment) -> None:
    """
    存在しない写真の添付は NotFoundError で、保存されない
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(NotFoundError):
        env.service.create_post(env.alice.id, PostInput("hi", uuid4()), NOW)

    assert env.posts.posts == []


def test_create_post_rejects_other_users_photo(env: Environment) -> None:
    """
    他人の写真は添付できない(ForbiddenError)
    @param env: Environment テスト環境
    @return None
    """

    photo = add_photo(env, env.bob)

    with pytest.raises(ForbiddenError):
        env.service.create_post(env.alice.id, PostInput("hi", photo.id), NOW)

    assert env.posts.posts == []


def test_create_reply_sets_parent_id(env: Environment) -> None:
    """
    parent_id を指定すると返信になる
    @param env: Environment テスト環境
    @return None
    """

    parent = env.service.create_post(env.alice.id, PostInput("parent"), NOW)

    reply = env.service.create_post(env.bob.id, PostInput("reply", parent_id=parent.post.id), NOW)

    assert reply.post.parent_id == parent.post.id


def test_create_reply_to_unknown_or_deleted_parent_is_not_found(env: Environment) -> None:
    """
    存在しない・削除済みの投稿には返信できない(NotFoundError)
    @param env: Environment テスト環境
    @return None
    """

    parent = env.service.create_post(env.alice.id, PostInput("parent"), NOW)
    env.service.delete_post(parent.post.id, env.alice.id, NOW)

    with pytest.raises(NotFoundError):
        env.service.create_post(env.bob.id, PostInput("r", parent_id=parent.post.id), NOW)
    with pytest.raises(NotFoundError):
        env.service.create_post(env.bob.id, PostInput("r", parent_id=uuid4()), NOW)


def test_list_replies_oldest_first_with_cursor(env: Environment) -> None:
    """
    返信が古い順に並び、カーソルで続きが取れる。トップレベルの投稿は混ざらない
    @param env: Environment テスト環境
    @return None
    """

    parent = env.service.create_post(env.alice.id, PostInput("parent"), NOW)
    for i in range(3):
        at = NOW + timedelta(minutes=i + 1)
        env.service.create_post(env.bob.id, PostInput(f"r{i}", parent_id=parent.post.id), at)
    env.service.create_post(env.bob.id, PostInput("other"), NOW)

    first = env.service.list_replies(parent.post.id, PageQuery(None, 2), env.alice.id)
    second = env.service.list_replies(parent.post.id, PageQuery(first.next_cursor, 2), env.alice.id)

    assert [v.post.body for v in first.items] == ["r0", "r1"]
    assert [v.post.body for v in second.items] == ["r2"]
    assert second.next_cursor is None


def test_list_replies_raises_not_found_for_unknown_parent(env: Environment) -> None:
    """
    存在しない投稿の返信一覧は NotFoundError
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(NotFoundError):
        env.service.list_replies(uuid4(), PageQuery(None, 1), env.alice.id)


def test_get_post_includes_reaction_count_and_my_reaction(env: Environment) -> None:
    """
    リアクション数と、閲覧者がリアクション済みかが付く
    @param env: Environment テスト環境
    @return None
    """

    created = env.service.create_post(env.alice.id, PostInput("hi"), NOW)
    env.reactions.add(Reaction(env.bob.id, created.post.id, NOW))

    as_bob = env.service.get_post(created.post.id, env.bob.id)
    as_alice = env.service.get_post(created.post.id, env.alice.id)

    assert (as_bob.reaction_count, as_bob.my_reaction) == (1, True)
    assert (as_alice.reaction_count, as_alice.my_reaction) == (1, False)
