from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Engine,
    ForeignKey,
    Index,
    String,
    Uuid,
    create_engine,
)
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.types import TypeDecorator


class UtcDateTime(TypeDecorator[datetime]):
    """日時をUTCで保存し、読み出し時に必ずタイムゾーン付きにする(SQLiteでも同じ挙動にするため)"""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """
        読み出した日時にUTCを付ける
        @param value: datetime | None DBから読んだ値
        @param dialect: Dialect 使用中のDB方言
        @return datetime | None: タイムゾーン付きの日時
        """

        if value is None or value.tzinfo is not None:
            return value
        return value.replace(tzinfo=UTC)

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """
        保存する日時をUTCにそろえる
        @param value: datetime | None 保存する値
        @param dialect: Dialect 使用中のDB方言
        @return datetime | None: UTCの日時。タイムゾーン無しは拒否する
        """

        if value is None:
            return value
        if value.tzinfo is None:
            raise ValueError("タイムゾーン無しの日時は保存できない")
        return value.astimezone(UTC)


class Base(DeclarativeBase):
    """ORMモデルの親"""

    type_annotation_map: dict[Any, Any] = {}


class UserRow(Base):
    """usersテーブル"""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    google_sub: Mapped[str] = mapped_column(String, unique=True)
    display_name: Mapped[str] = mapped_column(String)
    bio: Mapped[str | None] = mapped_column(String, nullable=True)
    # users と photos は互いに参照するので、use_alter で後からFKを付ける
    avatar_photo_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("photos.id", use_alter=True, name="fk_users_avatar_photo_id"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class PhotoRow(Base):
    """photosテーブル"""

    __tablename__ = "photos"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    storage_path: Mapped[str] = mapped_column(String)
    content_type: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class PostRow(Base):
    """postsテーブル"""

    __tablename__ = "posts"
    __table_args__ = (
        Index("ix_posts_author_created", "author_id", "created_at"),
        Index("ix_posts_parent_created", "parent_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    author_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(String)
    photo_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("photos.id"), nullable=True)
    parent_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("posts.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    deleted_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class FollowRow(Base):
    """followsテーブル。主キーで二重フォローを防ぎ、CHECKで自己フォローを防ぐ"""

    __tablename__ = "follows"
    __table_args__ = (
        CheckConstraint("follower_id <> followee_id", name="ck_follows_not_self"),
        Index("ix_follows_followee", "followee_id"),
    )

    follower_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), primary_key=True)
    followee_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class ReactionRow(Base):
    """reactionsテーブル。主キーで1人1投稿に1つにする"""

    __tablename__ = "reactions"

    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), primary_key=True)
    post_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("posts.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class MessageRow(Base):
    """messagesテーブル"""

    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_pair_created", "sender_id", "recipient_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    sender_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    recipient_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    deleted_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class RefreshTokenRow(Base):
    """refresh_tokensテーブル"""

    __tablename__ = "refresh_tokens"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(String, unique=True)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    """
    DB接続のセッション工場を作る
    @param database_url: str 接続先URL(.env から渡す)
    @return sessionmaker[Session]: セッション工場
    """

    engine: Engine = create_engine(database_url)
    return sessionmaker(bind=engine)


def create_all_tables(session_factory: sessionmaker[Session]) -> None:
    """
    テーブルを作る(テスト用DBの初期化に使う)
    @param session_factory: sessionmaker[Session] 対象DBのセッション工場
    @return None
    """

    Base.metadata.create_all(session_factory.kw["bind"])
