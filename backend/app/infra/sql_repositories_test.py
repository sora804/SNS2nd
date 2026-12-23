from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities import Follow, Message, Photo, Post, Reaction, RefreshToken, User
from app.domain.errors import NotFoundError
from app.domain.pagination import PageQuery
from app.infra.database import create_all_tables, create_session_factory
from app.infra.sql_repositories import (
    SqlFollowRepository,
    SqlMessageRepository,
    SqlPhotoRepository,
    SqlPostRepository,
    SqlReactionRepository,
    SqlRefreshTokenRepository,
    SqlUserRepository,
)

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
def session() -> Iterator[Session]:
    """
    テストごとに空のDBを作る(メモリ上のSQLite。本番のPostgreSQLとは別物)
    @param なし
    @return Iterator[Session]: DBセッション
    """

    factory = create_session_factory("sqlite://")
    create_all_tables(factory)
    with factory() as db_session:
        yield db_session
    factory.kw["bind"].dispose()


def make_user(google_sub: str = "sub-1") -> User:
    """
    テスト用のユーザーを作る
    @param google_sub: str Googleの不変ID
    @return User: ユーザー
    """

    return User(id=uuid4(), google_sub=google_sub, display_name="Taro", created_at=NOW)


def test_find_by_google_sub_returns_saved_user(session: Session) -> None:
    """
    保存したユーザーを google_sub で取得できる(日時はUTC付き)
    @param session: Session DBセッション
    @return None
    """

    repository = SqlUserRepository(session)
    user = make_user()
    repository.add(user)

    assert repository.find_by_google_sub("sub-1") == user


def test_find_by_google_sub_returns_none_when_missing(session: Session) -> None:
    """
    存在しない google_sub は None
    @param session: Session DBセッション
    @return None
    """

    assert SqlUserRepository(session).find_by_google_sub("none") is None


def test_add_user_rejects_duplicate_google_sub(session: Session) -> None:
    """
    同じ google_sub のユーザーは二重に保存できない(UNIQUE)
    @param session: Session DBセッション
    @return None
    """

    repository = SqlUserRepository(session)
    repository.add(make_user())

    with pytest.raises(IntegrityError):
        repository.add(make_user())


def make_token(user: User, token_hash: str = "hash-1") -> RefreshToken:
    """
    テスト用のリフレッシュトークンを作る
    @param user: User 持ち主
    @param token_hash: str ハッシュ値
    @return RefreshToken: トークン
    """

    return RefreshToken(id=uuid4(), user_id=user.id, token_hash=token_hash, expires_at=NOW)


def test_find_by_hash_returns_saved_token(session: Session) -> None:
    """
    保存したトークンをハッシュで取得できる
    @param session: Session DBセッション
    @return None
    """

    user = make_user()
    SqlUserRepository(session).add(user)
    repository = SqlRefreshTokenRepository(session)
    token = make_token(user)
    repository.add(token)

    assert repository.find_by_hash("hash-1") == token


def test_find_by_hash_returns_none_when_missing(session: Session) -> None:
    """
    存在しないハッシュは None
    @param session: Session DBセッション
    @return None
    """

    assert SqlRefreshTokenRepository(session).find_by_hash("none") is None


def test_revoke_sets_revoked_at(session: Session) -> None:
    """
    失効させると revoked_at が入る
    @param session: Session DBセッション
    @return None
    """

    user = make_user()
    SqlUserRepository(session).add(user)
    repository = SqlRefreshTokenRepository(session)
    token = make_token(user)
    repository.add(token)

    repository.revoke(token.id, NOW)

    found = repository.find_by_hash("hash-1")
    assert found is not None
    assert found.revoked_at == NOW


def test_revoke_ignores_unknown_token(session: Session) -> None:
    """
    存在しないトークンの失効は何も起きない
    @param session: Session DBセッション
    @return None
    """

    SqlRefreshTokenRepository(session).revoke(uuid4(), NOW)


def test_add_rejects_naive_datetime(session: Session) -> None:
    """
    タイムゾーン無しの日時は保存を拒否する(24時間判定のずれを防ぐ)
    @param session: Session DBセッション
    @return None
    """

    naive_user = User(id=uuid4(), google_sub="s", display_name="x", created_at=datetime(2026, 1, 1))

    with pytest.raises(Exception, match="タイムゾーン"):
        SqlUserRepository(session).add(naive_user)


def test_find_by_id_returns_saved_user_and_none_when_missing(session: Session) -> None:
    """
    IDで取得でき、存在しないIDは None
    @param session: Session DBセッション
    @return None
    """

    repository = SqlUserRepository(session)
    user = make_user()
    repository.add(user)

    assert repository.find_by_id(user.id) == user
    assert repository.find_by_id(uuid4()) is None


def test_update_user_saves_profile_but_keeps_google_sub(session: Session) -> None:
    """
    更新でプロフィールが変わり、google_sub と作成日時は変わらない
    @param session: Session DBセッション
    @return None
    """

    repository = SqlUserRepository(session)
    user = make_user()
    repository.add(user)

    changed = User(
        id=user.id,
        google_sub="tampered",
        display_name="Jiro",
        created_at=datetime(2030, 1, 1, tzinfo=UTC),
        bio="new",
    )
    repository.update(changed)

    found = repository.find_by_id(user.id)
    assert found is not None
    assert (found.display_name, found.bio) == ("Jiro", "new")
    assert (found.google_sub, found.created_at) == (user.google_sub, user.created_at)


def test_update_user_raises_not_found_when_missing(session: Session) -> None:
    """
    存在しないユーザーの更新は NotFoundError
    @param session: Session DBセッション
    @return None
    """

    with pytest.raises(NotFoundError):
        SqlUserRepository(session).update(make_user())


def make_post(author: User, minutes: int = 0, parent_id: UUID | None = None) -> Post:
    """
    テスト用の投稿を作る
    @param author: User 投稿者
    @param minutes: int 基準時刻からのずれ(分)
    @param parent_id: UUID | None 返信先
    @return Post: 投稿
    """

    return Post(
        id=uuid4(),
        author_id=author.id,
        body=f"post{minutes}",
        created_at=NOW + timedelta(minutes=minutes),
        parent_id=parent_id,
    )


def setup_posts(session: Session) -> tuple[SqlPostRepository, User]:
    """
    投稿者を保存し、投稿リポジトリを作る
    @param session: Session DBセッション
    @return tuple: 投稿リポジトリと投稿者
    """

    author = make_user()
    SqlUserRepository(session).add(author)
    return SqlPostRepository(session), author


def test_post_add_and_find_by_id(session: Session) -> None:
    """
    保存した投稿をIDで取得できる。存在しないIDは None
    @param session: Session DBセッション
    @return None
    """

    repository, author = setup_posts(session)
    post = make_post(author)
    repository.add(post)

    assert repository.find_by_id(post.id) == post
    assert repository.find_by_id(uuid4()) is None


def test_post_soft_delete_hides_post(session: Session) -> None:
    """
    論理削除した投稿は取得できず、存在しないIDの削除は何も起きない
    @param session: Session DBセッション
    @return None
    """

    repository, author = setup_posts(session)
    post = make_post(author)
    repository.add(post)

    repository.soft_delete(post.id, NOW)
    repository.soft_delete(uuid4(), NOW)

    assert repository.find_by_id(post.id) is None


def test_post_list_by_author_orders_filters_and_pages(session: Session) -> None:
    """
    新しい順で、削除済み・返信・他人の投稿を除き、cursor より古いものだけ返す
    @param session: Session DBセッション
    @return None
    """

    repository, author = setup_posts(session)
    other = make_user("sub-2")
    SqlUserRepository(session).add(other)
    posts = [make_post(author, i) for i in range(4)]
    for post in posts:
        repository.add(post)
    repository.add(make_post(author, 10, parent_id=posts[0].id))
    repository.add(make_post(other, 11))
    repository.soft_delete(posts[3].id, NOW)

    all_posts = repository.list_by_author(author.id, PageQuery(None, 10))
    older = repository.list_by_author(author.id, PageQuery(posts[2].created_at, 10))
    limited = repository.list_by_author(author.id, PageQuery(None, 1))

    assert [p.body for p in all_posts] == ["post2", "post1", "post0"]
    assert [p.body for p in older] == ["post1", "post0"]
    assert [p.body for p in limited] == ["post2"]


def test_photo_add_and_find_by_id(session: Session) -> None:
    """
    写真の情報を保存して取得できる。存在しないIDは None
    @param session: Session DBセッション
    @return None
    """

    owner = make_user()
    SqlUserRepository(session).add(owner)
    repository = SqlPhotoRepository(session)
    photo = Photo(uuid4(), owner.id, "a.jpg", "image/jpeg", NOW)

    repository.add(photo)

    assert repository.find_by_id(photo.id) == photo
    assert repository.find_by_id(uuid4()) is None


def test_post_and_avatar_can_reference_photo(session: Session) -> None:
    """
    投稿の photo_id とユーザーの avatar_photo_id に、写真を紐づけて保存できる
    @param session: Session DBセッション
    @return None
    """

    repository, author = setup_posts(session)
    photo = Photo(uuid4(), author.id, "a.jpg", "image/jpeg", NOW)
    SqlPhotoRepository(session).add(photo)
    post = make_post(author)
    post.photo_id = photo.id
    repository.add(post)
    author.avatar_photo_id = photo.id
    SqlUserRepository(session).update(author)

    assert repository.find_by_id(post.id) == post
    assert SqlUserRepository(session).find_by_id(author.id) == author


def test_post_list_replies_oldest_first_and_after_cursor(session: Session) -> None:
    """
    返信は古い順で、削除済み・他の投稿への返信を除き、cursor より新しいものだけ返す
    @param session: Session DBセッション
    @return None
    """

    repository, author = setup_posts(session)
    parent, other_parent = make_post(author, 0), make_post(author, 1)
    repository.add(parent)
    repository.add(other_parent)
    replies = [make_post(author, 10 + i, parent_id=parent.id) for i in range(3)]
    for reply in replies:
        repository.add(reply)
    repository.add(make_post(author, 20, parent_id=other_parent.id))
    repository.soft_delete(replies[2].id, NOW)

    all_replies = repository.list_replies(parent.id, PageQuery(None, 10))
    after = repository.list_replies(parent.id, PageQuery(replies[0].created_at, 10))

    assert [p.body for p in all_replies] == ["post10", "post11"]
    assert [p.body for p in after] == ["post11"]


def test_post_list_by_authors_filters_orders_and_pages(session: Session) -> None:
    """
    複数ユーザーの投稿を新しい順に返し、返信・削除済み・対象外のユーザーの投稿は除く
    @param session: Session DBセッション
    @return None
    """

    repository, first = setup_posts(session)
    second, outsider = make_user("sub-2"), make_user("sub-3")
    SqlUserRepository(session).add(second)
    SqlUserRepository(session).add(outsider)
    top = [make_post(first, 0), make_post(second, 1), make_post(first, 2)]
    for post in top:
        repository.add(post)
    repository.add(make_post(outsider, 3))
    repository.add(make_post(first, 4, parent_id=top[0].id))
    repository.soft_delete(top[2].id, NOW)

    rows = repository.list_by_authors([first.id, second.id], PageQuery(None, 10))
    older = repository.list_by_authors([first.id, second.id], PageQuery(top[1].created_at, 10))

    assert [p.body for p in rows] == ["post1", "post0"]
    assert [p.body for p in older] == ["post0"]


def make_two_users(session: Session) -> tuple[User, User]:
    """
    ユーザーを2人保存する
    @param session: Session DBセッション
    @return tuple: 2人のユーザー
    """

    first, second = make_user("sub-a"), make_user("sub-b")
    SqlUserRepository(session).add(first)
    SqlUserRepository(session).add(second)
    return first, second


def test_follow_add_is_idempotent_and_remove_works(session: Session) -> None:
    """
    二重に保存しても1件のまま、解除でき、無い関係の解除は何も起きない
    @param session: Session DBセッション
    @return None
    """

    a, b = make_two_users(session)
    repository = SqlFollowRepository(session)

    repository.add(Follow(a.id, b.id, NOW))
    repository.add(Follow(a.id, b.id, NOW + timedelta(hours=1)))
    assert repository.list_following(a.id, PageQuery(None, 10)) == [Follow(a.id, b.id, NOW)]

    repository.remove(a.id, b.id)
    repository.remove(a.id, b.id)
    assert repository.list_following(a.id, PageQuery(None, 10)) == []


def test_follow_lists_order_cursor_and_ids(session: Session) -> None:
    """
    フォロー中・フォロワーが新しい順で、cursor より古いものを返す。followee_ids は全員分
    @param session: Session DBセッション
    @return None
    """

    a, b = make_two_users(session)
    c = make_user("sub-c")
    SqlUserRepository(session).add(c)
    repository = SqlFollowRepository(session)
    repository.add(Follow(a.id, b.id, NOW))
    repository.add(Follow(a.id, c.id, NOW + timedelta(minutes=1)))

    following = repository.list_following(a.id, PageQuery(None, 10))
    older = repository.list_following(a.id, PageQuery(NOW + timedelta(minutes=1), 10))
    followers = repository.list_followers(b.id, PageQuery(None, 10))

    assert [f.followee_id for f in following] == [c.id, b.id]
    assert [f.followee_id for f in older] == [b.id]
    assert [f.follower_id for f in followers] == [a.id]
    assert set(repository.list_followee_ids(a.id)) == {b.id, c.id}
    assert repository.list_followee_ids(b.id) == []


def test_follow_self_is_rejected_by_database(session: Session) -> None:
    """
    自己フォローはDBのCHECK制約でも拒否される(アプリ側の検査をすり抜けた場合の保険)
    @param session: Session DBセッション
    @return None
    """

    a, _ = make_two_users(session)

    with pytest.raises(IntegrityError):
        SqlFollowRepository(session).add(Follow(a.id, a.id, NOW))


def test_reaction_add_idempotent_remove_count_and_reacted(session: Session) -> None:
    """
    リアクションの二重保存は1件、解除でき、数と自分の分をまとめて取得できる
    @param session: Session DBセッション
    @return None
    """

    repository, author = setup_posts(session)
    other = make_user("sub-o")
    SqlUserRepository(session).add(other)
    liked, plain = make_post(author, 0), make_post(author, 1)
    repository.add(liked)
    repository.add(plain)
    reactions = SqlReactionRepository(session)

    reactions.add(Reaction(author.id, liked.id, NOW))
    reactions.add(Reaction(author.id, liked.id, NOW))
    reactions.add(Reaction(other.id, liked.id, NOW))
    ids = [liked.id, plain.id]

    assert reactions.count_by_post_ids(ids) == {liked.id: 2}
    assert reactions.find_reacted_post_ids(author.id, ids) == {liked.id}
    assert reactions.find_reacted_post_ids(other.id, [plain.id]) == set()

    reactions.remove(other.id, liked.id)
    reactions.remove(other.id, liked.id)
    assert reactions.count_by_post_ids(ids) == {liked.id: 1}


def make_message(sender: User, recipient: User, minutes: int) -> Message:
    """
    テスト用のDMを作る
    @param sender: User 送信者
    @param recipient: User 受信者
    @param minutes: int 基準時刻からのずれ(分)
    @return Message: メッセージ
    """

    return Message(
        id=uuid4(),
        sender_id=sender.id,
        recipient_id=recipient.id,
        body=f"m{minutes}",
        created_at=NOW + timedelta(minutes=minutes),
    )


def test_message_add_find_and_soft_delete(session: Session) -> None:
    """
    保存・取得でき、論理削除すると取得できない。存在しないIDの削除は何も起きない
    @param session: Session DBセッション
    @return None
    """

    a, b = make_two_users(session)
    repository = SqlMessageRepository(session)
    message = make_message(a, b, 0)
    repository.add(message)

    assert repository.find_by_id(message.id) == message
    repository.soft_delete(message.id, NOW)
    repository.soft_delete(uuid4(), NOW)
    assert repository.find_by_id(message.id) is None
    assert repository.find_by_id(uuid4()) is None


def test_message_list_between_only_the_pair(session: Session) -> None:
    """
    2人の間のやり取りだけを新しい順に返す(第三者との分・削除済みは除く)。cursor より古いもの
    @param session: Session DBセッション
    @return None
    """

    a, b = make_two_users(session)
    c = make_user("sub-c")
    SqlUserRepository(session).add(c)
    repository = SqlMessageRepository(session)
    messages = [make_message(a, b, 0), make_message(b, a, 1), make_message(a, b, 2)]
    for message in messages:
        repository.add(message)
    repository.add(make_message(a, c, 3))
    repository.soft_delete(messages[2].id, NOW)

    rows = repository.list_between(a.id, b.id, PageQuery(None, 10))
    older = repository.list_between(b.id, a.id, PageQuery(messages[1].created_at, 10))

    assert [m.body for m in rows] == ["m1", "m0"]
    assert [m.body for m in older] == ["m0"]


def test_message_list_latest_per_peer(session: Session) -> None:
    """
    相手ごとに最新の1件(送受信どちらも)を新しい順に返し、削除済みは最新として扱わない
    @param session: Session DBセッション
    @return None
    """

    a, b = make_two_users(session)
    c = make_user("sub-c")
    SqlUserRepository(session).add(c)
    repository = SqlMessageRepository(session)
    repository.add(make_message(a, b, 0))
    repository.add(make_message(b, a, 1))
    deleted = make_message(a, b, 2)
    repository.add(deleted)
    repository.soft_delete(deleted.id, NOW)
    repository.add(make_message(c, a, 3))

    latest = repository.list_latest_per_peer(a.id)

    assert [m.body for m in latest] == ["m3", "m1"]
    assert repository.list_latest_per_peer(uuid4()) == []
