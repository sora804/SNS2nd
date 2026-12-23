from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from app.domain.entities import (
    Follow,
    GoogleIdentity,
    Message,
    Photo,
    Post,
    Reaction,
    RefreshToken,
    User,
)
from app.domain.pagination import PageQuery


class UserRepository(ABC):
    """ユーザーの保存・取得"""

    @abstractmethod
    def find_by_google_sub(self, google_sub: str) -> User | None:
        """
        google_sub でユーザーを探す
        @param google_sub: str Googleの不変ID
        @return User | None: 見つからなければ None
        """

    @abstractmethod
    def find_by_id(self, user_id: UUID) -> User | None:
        """
        IDでユーザーを探す
        @param user_id: UUID ユーザーのID
        @return User | None: 見つからなければ None
        """

    @abstractmethod
    def add(self, user: User) -> None:
        """
        ユーザーを保存する
        @param user: User 保存するユーザー
        @return None
        """

    @abstractmethod
    def update(self, user: User) -> None:
        """
        既存ユーザーの内容を上書き保存する
        @param user: User 更新後のユーザー
        @return None
        """


class RefreshTokenRepository(ABC):
    """リフレッシュトークンの保存・取得・失効"""

    @abstractmethod
    def add(self, token: RefreshToken) -> None:
        """
        リフレッシュトークンを保存する
        @param token: RefreshToken 保存するトークン
        @return None
        """

    @abstractmethod
    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        """
        ハッシュでトークンを探す
        @param token_hash: str トークンのハッシュ
        @return RefreshToken | None: 見つからなければ None
        """

    @abstractmethod
    def revoke(self, token_id: UUID, now: datetime) -> None:
        """
        トークンを失効させる
        @param token_id: UUID 失効させるトークンのID
        @param now: datetime 失効時刻
        @return None
        """


class GoogleTokenVerifier(ABC):
    """Google ID Tokenの検証"""

    @abstractmethod
    def verify(self, id_token: str) -> GoogleIdentity:
        """
        ID Tokenを検証する
        @param id_token: str アプリが受け取ったID Token
        @return GoogleIdentity: 検証結果。不正・期限切れなら UnauthorizedError
        """


class AccessTokenIssuer(ABC):
    """アクセストークン(JWT)の発行"""

    @abstractmethod
    def issue(self, user_id: UUID, now: datetime) -> str:
        """
        アクセストークンを発行する
        @param user_id: UUID 対象ユーザーのID
        @param now: datetime 発行時刻
        @return str: JWT
        """


class AccessTokenVerifier(ABC):
    """アクセストークン(JWT)の検証"""

    @abstractmethod
    def verify(self, token: str, now: datetime) -> UUID:
        """
        アクセストークンを検証してユーザーIDを取り出す
        @param token: str JWT
        @param now: datetime 現在時刻
        @return UUID: ユーザーID。不正・期限切れなら UnauthorizedError
        """


class TokenHasher(ABC):
    """トークンのハッシュ化"""

    @abstractmethod
    def hash(self, raw_token: str) -> str:
        """
        トークンをハッシュ化する
        @param raw_token: str 生のトークン
        @return str: ハッシュ値
        """


class RefreshTokenGenerator(ABC):
    """リフレッシュトークンの生成"""

    @abstractmethod
    def generate(self) -> str:
        """
        推測できないトークンを作る
        @param なし
        @return str: 生のトークン
        """


class PostRepository(ABC):
    """投稿の保存・取得・論理削除"""

    @abstractmethod
    def add(self, post: Post) -> None:
        """
        投稿を保存する
        @param post: Post 保存する投稿
        @return None
        """

    @abstractmethod
    def find_by_id(self, post_id: UUID) -> Post | None:
        """
        IDで投稿を探す(削除済みは見つからない扱い)
        @param post_id: UUID 投稿のID
        @return Post | None: 見つからなければ None
        """

    @abstractmethod
    def soft_delete(self, post_id: UUID, now: datetime) -> None:
        """
        投稿を論理削除する(deleted_at に時刻を入れる)
        @param post_id: UUID 削除する投稿のID
        @param now: datetime 削除時刻
        @return None
        """

    @abstractmethod
    def list_replies(self, parent_id: UUID, query: PageQuery) -> list[Post]:
        """
        投稿への返信を古い順に取得する。削除済みは除く
        @param parent_id: UUID 返信先の投稿のID
        @param query: PageQuery cursor より新しいものを limit 件まで
        @return list[Post]: 返信の一覧
        """

    @abstractmethod
    def list_by_authors(self, author_ids: list[UUID], query: PageQuery) -> list[Post]:
        """
        複数ユーザーの投稿(返信を除く)を新しい順に取得する。削除済みは除く(タイムライン用)
        @param author_ids: list[UUID] 投稿者のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Post]: 投稿の一覧
        """

    @abstractmethod
    def list_by_author(self, author_id: UUID, query: PageQuery) -> list[Post]:
        """
        ユーザーの投稿(返信を除く)を新しい順に取得する。削除済みは除く
        @param author_id: UUID 投稿者のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Post]: 投稿の一覧
        """


class PhotoRepository(ABC):
    """写真の情報(DB)の保存・取得"""

    @abstractmethod
    def add(self, photo: Photo) -> None:
        """
        写真の情報を保存する
        @param photo: Photo 保存する写真の情報
        @return None
        """

    @abstractmethod
    def find_by_id(self, photo_id: UUID) -> Photo | None:
        """
        IDで写真の情報を探す
        @param photo_id: UUID 写真のID
        @return Photo | None: 見つからなければ None
        """


class PhotoStorage(ABC):
    """写真ファイル本体の保存・取得(保存先はボリューム。S3などに替えられる)"""

    @abstractmethod
    def save(self, storage_path: str, content: bytes) -> None:
        """
        ファイルを保存する
        @param storage_path: str 保存先の相対パス
        @param content: bytes ファイルの中身
        @return None
        """

    @abstractmethod
    def load(self, storage_path: str) -> bytes:
        """
        ファイルを読み出す
        @param storage_path: str 保存先の相対パス
        @return bytes: ファイルの中身。無ければ NotFoundError
        """


class FollowRepository(ABC):
    """フォロー関係の保存・取得"""

    @abstractmethod
    def add(self, follow: Follow) -> None:
        """
        フォローを保存する。既にあれば何もしない(冪等)
        @param follow: Follow 保存するフォロー
        @return None
        """

    @abstractmethod
    def remove(self, follower_id: UUID, followee_id: UUID) -> None:
        """
        フォローを解除する。無ければ何もしない(冪等)
        @param follower_id: UUID フォローしている側のID
        @param followee_id: UUID フォローされている側のID
        @return None
        """

    @abstractmethod
    def list_following(self, user_id: UUID, query: PageQuery) -> list[Follow]:
        """
        ユーザーがフォローしている関係を、新しい順に取得する
        @param user_id: UUID フォローしている側のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

    @abstractmethod
    def list_followers(self, user_id: UUID, query: PageQuery) -> list[Follow]:
        """
        ユーザーをフォローしている関係を、新しい順に取得する
        @param user_id: UUID フォローされている側のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

    @abstractmethod
    def list_followee_ids(self, user_id: UUID) -> list[UUID]:
        """
        ユーザーがフォローしている全員のIDを取得する(タイムライン用)
        @param user_id: UUID フォローしている側のID
        @return list[UUID]: フォローされている側のID
        """


class ReactionRepository(ABC):
    """リアクションの保存・集計"""

    @abstractmethod
    def add(self, reaction: Reaction) -> None:
        """
        リアクションを保存する。既にあれば何もしない(冪等)
        @param reaction: Reaction 保存するリアクション
        @return None
        """

    @abstractmethod
    def remove(self, user_id: UUID, post_id: UUID) -> None:
        """
        リアクションを外す。無ければ何もしない(冪等)
        @param user_id: UUID リアクションした人のID
        @param post_id: UUID 投稿のID
        @return None
        """

    @abstractmethod
    def count_by_post_ids(self, post_ids: list[UUID]) -> dict[UUID, int]:
        """
        投稿ごとのリアクション数を数える
        @param post_ids: list[UUID] 投稿のID
        @return dict[UUID, int]: 投稿ID→数(0件の投稿は含まれない)
        """

    @abstractmethod
    def find_reacted_post_ids(self, user_id: UUID, post_ids: list[UUID]) -> set[UUID]:
        """
        ユーザーがリアクション済みの投稿を調べる
        @param user_id: UUID リアクションした人のID
        @param post_ids: list[UUID] 調べる投稿のID
        @return set[UUID]: リアクション済みの投稿ID
        """


class MessageRepository(ABC):
    """DMの保存・取得・論理削除"""

    @abstractmethod
    def add(self, message: Message) -> None:
        """
        メッセージを保存する
        @param message: Message 保存するメッセージ
        @return None
        """

    @abstractmethod
    def find_by_id(self, message_id: UUID) -> Message | None:
        """
        IDでメッセージを探す(削除済みは見つからない扱い)
        @param message_id: UUID メッセージのID
        @return Message | None: 見つからなければ None
        """

    @abstractmethod
    def soft_delete(self, message_id: UUID, now: datetime) -> None:
        """
        メッセージを論理削除する
        @param message_id: UUID 削除するメッセージのID
        @param now: datetime 削除時刻
        @return None
        """

    @abstractmethod
    def list_between(self, user_id: UUID, peer_id: UUID, query: PageQuery) -> list[Message]:
        """
        2人の間のメッセージを新しい順に取得する。削除済みは除く
        @param user_id: UUID 閲覧する本人のID
        @param peer_id: UUID 相手のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Message]: メッセージの一覧(当事者の分だけ)
        """

    @abstractmethod
    def list_latest_per_peer(self, user_id: UUID) -> list[Message]:
        """
        相手ごとの最新メッセージを、新しい順に取得する。削除済みは除く
        @param user_id: UUID 閲覧する本人のID(送信・受信のどちらも対象)
        @return list[Message]: 相手ごとに1件
        """
