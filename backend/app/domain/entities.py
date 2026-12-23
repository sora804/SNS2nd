from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class User:
    """ユーザー(usersテーブルに対応)"""

    id: UUID
    google_sub: str
    display_name: str
    created_at: datetime
    bio: str | None = None
    avatar_photo_id: UUID | None = None


@dataclass
class RefreshToken:
    """リフレッシュトークン。生の値は持たずハッシュだけ保存する"""

    id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    revoked_at: datetime | None = None


@dataclass(frozen=True)
class TokenPair:
    """ログイン・更新で返す2種類のトークン"""

    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class GoogleIdentity:
    """Google ID Tokenの検証結果"""

    sub: str
    name: str


@dataclass
class Post:
    """投稿(postsテーブルに対応)。parent_id があれば返信"""

    id: UUID
    author_id: UUID
    body: str
    created_at: datetime
    photo_id: UUID | None = None
    parent_id: UUID | None = None
    deleted_at: datetime | None = None


@dataclass(frozen=True)
class PostView:
    """投稿と、その投稿者をまとめたもの(画面に返す単位)"""

    post: Post
    author: User
    reaction_count: int = 0
    my_reaction: bool = False


@dataclass(frozen=True)
class Photo:
    """写真(photosテーブルに対応)。ファイル本体はボリュームに置く"""

    id: UUID
    owner_id: UUID
    storage_path: str
    content_type: str
    created_at: datetime


@dataclass(frozen=True)
class PhotoFile:
    """写真の情報と本体のバイト列(配信用)"""

    photo: Photo
    content: bytes


@dataclass(frozen=True)
class Follow:
    """フォロー関係(followsテーブルに対応)"""

    follower_id: UUID
    followee_id: UUID
    created_at: datetime


@dataclass(frozen=True)
class Reaction:
    """投稿へのリアクション(reactionsテーブルに対応。種類は「いいね」のみ)"""

    user_id: UUID
    post_id: UUID
    created_at: datetime


@dataclass
class Message:
    """DM(messagesテーブルに対応)"""

    id: UUID
    sender_id: UUID
    recipient_id: UUID
    body: str
    created_at: datetime
    deleted_at: datetime | None = None


@dataclass(frozen=True)
class Conversation:
    """会話の一覧の1行分: 相手と、その相手との最新のメッセージ"""

    peer: User
    last_message: Message
