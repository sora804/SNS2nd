from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.domain.entities import Follow, Message, Photo, Post, Reaction, RefreshToken, User
from app.domain.errors import NotFoundError
from app.domain.interfaces import (
    FollowRepository,
    MessageRepository,
    PhotoRepository,
    PostRepository,
    ReactionRepository,
    RefreshTokenRepository,
    UserRepository,
)
from app.domain.pagination import PageQuery
from app.infra.database import (
    FollowRow,
    MessageRow,
    PhotoRow,
    PostRow,
    ReactionRow,
    RefreshTokenRow,
    UserRow,
)


class SqlUserRepository(UserRepository):
    """SQLAlchemyによるユーザーの保存・取得"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def find_by_google_sub(self, google_sub: str) -> User | None:
        """
        google_sub でユーザーを探す
        @param google_sub: str Googleの不変ID
        @return User | None: 見つからなければ None
        """

        row = self._session.scalar(select(UserRow).where(UserRow.google_sub == google_sub))
        return self._to_entity(row)

    def find_by_id(self, user_id: UUID) -> User | None:
        """
        IDでユーザーを探す
        @param user_id: UUID ユーザーのID
        @return User | None: 見つからなければ None
        """

        return self._to_entity(self._session.get(UserRow, user_id))

    def add(self, user: User) -> None:
        """
        ユーザーを保存する
        @param user: User 保存するユーザー
        @return None
        """

        self._session.add(
            UserRow(
                id=user.id,
                google_sub=user.google_sub,
                display_name=user.display_name,
                bio=user.bio,
                avatar_photo_id=user.avatar_photo_id,
                created_at=user.created_at,
            )
        )
        self._session.commit()

    def update(self, user: User) -> None:
        """
        既存ユーザーのプロフィールを上書き保存する(google_sub と作成日時は変えない)
        @param user: User 更新後のユーザー
        @return None
        """

        row = self._session.get(UserRow, user.id)
        if row is None:
            raise NotFoundError("更新対象のユーザーが存在しない")
        row.display_name = user.display_name
        row.bio = user.bio
        row.avatar_photo_id = user.avatar_photo_id
        self._session.commit()

    @staticmethod
    def _to_entity(row: UserRow | None) -> User | None:
        """
        DBの行をUserに変換する
        @param row: UserRow | None DBの行
        @return User | None: 行が無ければ None
        """

        if row is None:
            return None
        return User(
            id=row.id,
            google_sub=row.google_sub,
            display_name=row.display_name,
            created_at=row.created_at,
            bio=row.bio,
            avatar_photo_id=row.avatar_photo_id,
        )


class SqlRefreshTokenRepository(RefreshTokenRepository):
    """SQLAlchemyによるリフレッシュトークンの保存・取得・失効"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def add(self, token: RefreshToken) -> None:
        """
        リフレッシュトークンを保存する
        @param token: RefreshToken 保存するトークン
        @return None
        """

        self._session.add(
            RefreshTokenRow(
                id=token.id,
                user_id=token.user_id,
                token_hash=token.token_hash,
                expires_at=token.expires_at,
                revoked_at=token.revoked_at,
            )
        )
        self._session.commit()

    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        """
        ハッシュでトークンを探す
        @param token_hash: str トークンのハッシュ
        @return RefreshToken | None: 見つからなければ None
        """

        row = self._session.scalar(
            select(RefreshTokenRow).where(RefreshTokenRow.token_hash == token_hash)
        )
        if row is None:
            return None
        return RefreshToken(
            id=row.id,
            user_id=row.user_id,
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
        )

    def revoke(self, token_id: UUID, now: datetime) -> None:
        """
        トークンを失効させる。存在しなければ何もしない
        @param token_id: UUID 失効させるトークンのID
        @param now: datetime 失効時刻
        @return None
        """

        row = self._session.get(RefreshTokenRow, token_id)
        if row is None:
            return
        row.revoked_at = now
        self._session.commit()


class SqlPostRepository(PostRepository):
    """SQLAlchemyによる投稿の保存・取得・論理削除"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def add(self, post: Post) -> None:
        """
        投稿を保存する
        @param post: Post 保存する投稿
        @return None
        """

        self._session.add(
            PostRow(
                id=post.id,
                author_id=post.author_id,
                body=post.body,
                photo_id=post.photo_id,
                parent_id=post.parent_id,
                created_at=post.created_at,
                deleted_at=post.deleted_at,
            )
        )
        self._session.commit()

    def find_by_id(self, post_id: UUID) -> Post | None:
        """
        IDで投稿を探す(削除済みは見つからない扱い)
        @param post_id: UUID 投稿のID
        @return Post | None: 見つからなければ None
        """

        row = self._session.scalar(
            select(PostRow).where(PostRow.id == post_id, PostRow.deleted_at.is_(None))
        )
        return None if row is None else self._to_entity(row)

    def soft_delete(self, post_id: UUID, now: datetime) -> None:
        """
        投稿を論理削除する。存在しなければ何もしない
        @param post_id: UUID 削除する投稿のID
        @param now: datetime 削除時刻
        @return None
        """

        row = self._session.get(PostRow, post_id)
        if row is None:
            return
        row.deleted_at = now
        self._session.commit()

    def list_by_author(self, author_id: UUID, query: PageQuery) -> list[Post]:
        """
        ユーザーの投稿(返信・削除済みを除く)を新しい順に取得する
        @param author_id: UUID 投稿者のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Post]: 投稿の一覧
        """

        statement = select(PostRow).where(
            PostRow.author_id == author_id,
            PostRow.parent_id.is_(None),
            PostRow.deleted_at.is_(None),
        )
        if query.cursor is not None:
            statement = statement.where(PostRow.created_at < query.cursor)
        rows = self._session.scalars(
            statement.order_by(PostRow.created_at.desc()).limit(query.limit)
        )
        return [self._to_entity(row) for row in rows]

    def list_replies(self, parent_id: UUID, query: PageQuery) -> list[Post]:
        """
        投稿への返信を古い順に取得する。削除済みは除く
        @param parent_id: UUID 返信先の投稿のID
        @param query: PageQuery cursor より新しいものを limit 件まで
        @return list[Post]: 返信の一覧
        """

        statement = select(PostRow).where(
            PostRow.parent_id == parent_id, PostRow.deleted_at.is_(None)
        )
        if query.cursor is not None:
            statement = statement.where(PostRow.created_at > query.cursor)
        rows = self._session.scalars(
            statement.order_by(PostRow.created_at.asc()).limit(query.limit)
        )
        return [self._to_entity(row) for row in rows]

    def list_by_authors(self, author_ids: list[UUID], query: PageQuery) -> list[Post]:
        """
        複数ユーザーの投稿(返信を除く)を新しい順に取得する。削除済みは除く
        @param author_ids: list[UUID] 投稿者のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Post]: 投稿の一覧
        """

        statement = select(PostRow).where(
            PostRow.author_id.in_(author_ids),
            PostRow.parent_id.is_(None),
            PostRow.deleted_at.is_(None),
        )
        if query.cursor is not None:
            statement = statement.where(PostRow.created_at < query.cursor)
        rows = self._session.scalars(
            statement.order_by(PostRow.created_at.desc()).limit(query.limit)
        )
        return [self._to_entity(row) for row in rows]

    @staticmethod
    def _to_entity(row: PostRow) -> Post:
        """
        DBの行をPostに変換する
        @param row: PostRow DBの行
        @return Post: 投稿
        """

        return Post(
            id=row.id,
            author_id=row.author_id,
            body=row.body,
            created_at=row.created_at,
            photo_id=row.photo_id,
            parent_id=row.parent_id,
            deleted_at=row.deleted_at,
        )


class SqlPhotoRepository(PhotoRepository):
    """SQLAlchemyによる写真の情報の保存・取得"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def add(self, photo: Photo) -> None:
        """
        写真の情報を保存する
        @param photo: Photo 保存する写真の情報
        @return None
        """

        self._session.add(
            PhotoRow(
                id=photo.id,
                owner_id=photo.owner_id,
                storage_path=photo.storage_path,
                content_type=photo.content_type,
                created_at=photo.created_at,
            )
        )
        self._session.commit()

    def find_by_id(self, photo_id: UUID) -> Photo | None:
        """
        IDで写真の情報を探す
        @param photo_id: UUID 写真のID
        @return Photo | None: 見つからなければ None
        """

        row = self._session.get(PhotoRow, photo_id)
        if row is None:
            return None
        return Photo(
            id=row.id,
            owner_id=row.owner_id,
            storage_path=row.storage_path,
            content_type=row.content_type,
            created_at=row.created_at,
        )


class SqlFollowRepository(FollowRepository):
    """SQLAlchemyによるフォロー関係の保存・取得"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def add(self, follow: Follow) -> None:
        """
        フォローを保存する。既にあれば何もしない(冪等)
        @param follow: Follow 保存するフォロー
        @return None
        """

        if self._session.get(FollowRow, (follow.follower_id, follow.followee_id)) is not None:
            return
        self._session.add(
            FollowRow(
                follower_id=follow.follower_id,
                followee_id=follow.followee_id,
                created_at=follow.created_at,
            )
        )
        self._session.commit()

    def remove(self, follower_id: UUID, followee_id: UUID) -> None:
        """
        フォローを解除する。無ければ何もしない(冪等)
        @param follower_id: UUID フォローしている側のID
        @param followee_id: UUID フォローされている側のID
        @return None
        """

        row = self._session.get(FollowRow, (follower_id, followee_id))
        if row is None:
            return
        self._session.delete(row)
        self._session.commit()

    def list_following(self, user_id: UUID, query: PageQuery) -> list[Follow]:
        """
        ユーザーがフォローしている関係を、新しい順に取得する
        @param user_id: UUID フォローしている側のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

        return self._list(FollowRow.follower_id == user_id, query)

    def list_followers(self, user_id: UUID, query: PageQuery) -> list[Follow]:
        """
        ユーザーをフォローしている関係を、新しい順に取得する
        @param user_id: UUID フォローされている側のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

        return self._list(FollowRow.followee_id == user_id, query)

    def list_followee_ids(self, user_id: UUID) -> list[UUID]:
        """
        ユーザーがフォローしている全員のIDを取得する
        @param user_id: UUID フォローしている側のID
        @return list[UUID]: フォローされている側のID
        """

        rows = self._session.scalars(
            select(FollowRow.followee_id).where(FollowRow.follower_id == user_id)
        )
        return list(rows)

    def _list(self, condition: ColumnElement[bool], query: PageQuery) -> list[Follow]:
        """
        条件に合うフォローを新しい順に取得する
        @param condition: ColumnElement[bool] 絞り込み条件
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

        statement = select(FollowRow).where(condition)
        if query.cursor is not None:
            statement = statement.where(FollowRow.created_at < query.cursor)
        rows = self._session.scalars(
            statement.order_by(FollowRow.created_at.desc()).limit(query.limit)
        )
        return [Follow(r.follower_id, r.followee_id, r.created_at) for r in rows]


class SqlReactionRepository(ReactionRepository):
    """SQLAlchemyによるリアクションの保存・集計"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def add(self, reaction: Reaction) -> None:
        """
        リアクションを保存する。既にあれば何もしない(冪等)
        @param reaction: Reaction 保存するリアクション
        @return None
        """

        if self._session.get(ReactionRow, (reaction.user_id, reaction.post_id)) is not None:
            return
        self._session.add(
            ReactionRow(
                user_id=reaction.user_id,
                post_id=reaction.post_id,
                created_at=reaction.created_at,
            )
        )
        self._session.commit()

    def remove(self, user_id: UUID, post_id: UUID) -> None:
        """
        リアクションを外す。無ければ何もしない(冪等)
        @param user_id: UUID リアクションした人のID
        @param post_id: UUID 投稿のID
        @return None
        """

        row = self._session.get(ReactionRow, (user_id, post_id))
        if row is None:
            return
        self._session.delete(row)
        self._session.commit()

    def count_by_post_ids(self, post_ids: list[UUID]) -> dict[UUID, int]:
        """
        投稿ごとのリアクション数を数える
        @param post_ids: list[UUID] 投稿のID
        @return dict[UUID, int]: 投稿ID→数(0件の投稿は含まれない)
        """

        rows = self._session.execute(
            select(ReactionRow.post_id, func.count())
            .where(ReactionRow.post_id.in_(post_ids))
            .group_by(ReactionRow.post_id)
        )
        return {post_id: count for post_id, count in rows}

    def find_reacted_post_ids(self, user_id: UUID, post_ids: list[UUID]) -> set[UUID]:
        """
        ユーザーがリアクション済みの投稿を調べる
        @param user_id: UUID リアクションした人のID
        @param post_ids: list[UUID] 調べる投稿のID
        @return set[UUID]: リアクション済みの投稿ID
        """

        rows = self._session.scalars(
            select(ReactionRow.post_id).where(
                ReactionRow.user_id == user_id, ReactionRow.post_id.in_(post_ids)
            )
        )
        return set(rows)


class SqlMessageRepository(MessageRepository):
    """SQLAlchemyによるDMの保存・取得・論理削除"""

    def __init__(self, session: Session) -> None:
        """
        @param session: Session 使うDBセッション
        @return None
        """

        self._session = session

    def add(self, message: Message) -> None:
        """
        メッセージを保存する
        @param message: Message 保存するメッセージ
        @return None
        """

        self._session.add(
            MessageRow(
                id=message.id,
                sender_id=message.sender_id,
                recipient_id=message.recipient_id,
                body=message.body,
                created_at=message.created_at,
                deleted_at=message.deleted_at,
            )
        )
        self._session.commit()

    def find_by_id(self, message_id: UUID) -> Message | None:
        """
        IDでメッセージを探す(削除済みは見つからない扱い)
        @param message_id: UUID メッセージのID
        @return Message | None: 見つからなければ None
        """

        row = self._session.scalar(
            select(MessageRow).where(MessageRow.id == message_id, MessageRow.deleted_at.is_(None))
        )
        return None if row is None else self._to_entity(row)

    def soft_delete(self, message_id: UUID, now: datetime) -> None:
        """
        メッセージを論理削除する。存在しなければ何もしない
        @param message_id: UUID 削除するメッセージのID
        @param now: datetime 削除時刻
        @return None
        """

        row = self._session.get(MessageRow, message_id)
        if row is None:
            return
        row.deleted_at = now
        self._session.commit()

    def list_between(self, user_id: UUID, peer_id: UUID, query: PageQuery) -> list[Message]:
        """
        2人の間のメッセージを新しい順に取得する。削除済みは除く
        @param user_id: UUID 閲覧する本人のID
        @param peer_id: UUID 相手のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Message]: メッセージの一覧
        """

        statement = select(MessageRow).where(
            MessageRow.deleted_at.is_(None),
            or_(
                (MessageRow.sender_id == user_id) & (MessageRow.recipient_id == peer_id),
                (MessageRow.sender_id == peer_id) & (MessageRow.recipient_id == user_id),
            ),
        )
        if query.cursor is not None:
            statement = statement.where(MessageRow.created_at < query.cursor)
        rows = self._session.scalars(
            statement.order_by(MessageRow.created_at.desc()).limit(query.limit)
        )
        return [self._to_entity(row) for row in rows]

    def list_latest_per_peer(self, user_id: UUID) -> list[Message]:
        """
        相手ごとの最新メッセージを、新しい順に取得する。削除済みは除く
        @param user_id: UUID 閲覧する本人のID
        @return list[Message]: 相手ごとに1件
        """

        # 自分が関わる全件を新しい順に読み、相手ごとに最初の1件だけ残す(件数が少ない前提)
        rows = self._session.scalars(
            select(MessageRow)
            .where(
                MessageRow.deleted_at.is_(None),
                or_(MessageRow.sender_id == user_id, MessageRow.recipient_id == user_id),
            )
            .order_by(MessageRow.created_at.desc())
        )
        latest: dict[UUID, Message] = {}
        for row in rows:
            peer_id = row.recipient_id if row.sender_id == user_id else row.sender_id
            latest.setdefault(peer_id, self._to_entity(row))
        return list(latest.values())

    @staticmethod
    def _to_entity(row: MessageRow) -> Message:
        """
        DBの行をMessageに変換する
        @param row: MessageRow DBの行
        @return Message: メッセージ
        """

        return Message(
            id=row.id,
            sender_id=row.sender_id,
            recipient_id=row.recipient_id,
            body=row.body,
            created_at=row.created_at,
            deleted_at=row.deleted_at,
        )
