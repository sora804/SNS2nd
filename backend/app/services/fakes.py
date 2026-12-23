from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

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
from app.domain.errors import NotFoundError, UnauthorizedError
from app.domain.interfaces import (
    AccessTokenIssuer,
    FollowRepository,
    GoogleTokenVerifier,
    MessageRepository,
    PhotoRepository,
    PhotoStorage,
    PostRepository,
    ReactionRepository,
    RefreshTokenGenerator,
    RefreshTokenRepository,
    TokenHasher,
    UserRepository,
)
from app.domain.pagination import PageQuery


class InMemoryUserRepository(UserRepository):
    """テスト用のメモリ上のユーザー保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.users: list[User] = []

    def find_by_google_sub(self, google_sub: str) -> User | None:
        """
        google_sub でユーザーを探す
        @param google_sub: str Googleの不変ID
        @return User | None: 見つからなければ None
        """

        return next((u for u in self.users if u.google_sub == google_sub), None)

    def find_by_id(self, user_id: UUID) -> User | None:
        """
        IDでユーザーを探す
        @param user_id: UUID ユーザーのID
        @return User | None: 見つからなければ None
        """

        return next((u for u in self.users if u.id == user_id), None)

    def add(self, user: User) -> None:
        """
        ユーザーを保存する
        @param user: User 保存するユーザー
        @return None
        """

        self.users.append(user)

    def update(self, user: User) -> None:
        """
        同じIDのユーザーを置き換える
        @param user: User 更新後のユーザー
        @return None
        """

        self.users = [user if u.id == user.id else u for u in self.users]


class InMemoryRefreshTokenRepository(RefreshTokenRepository):
    """テスト用のメモリ上のリフレッシュトークン保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.tokens: list[RefreshToken] = []

    def add(self, token: RefreshToken) -> None:
        """
        トークンを保存する
        @param token: RefreshToken 保存するトークン
        @return None
        """

        self.tokens.append(token)

    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        """
        ハッシュでトークンを探す
        @param token_hash: str トークンのハッシュ
        @return RefreshToken | None: 見つからなければ None
        """

        return next((t for t in self.tokens if t.token_hash == token_hash), None)

    def revoke(self, token_id: UUID, now: datetime) -> None:
        """
        トークンを失効させる
        @param token_id: UUID 失効させるトークンのID
        @param now: datetime 失効時刻
        @return None
        """

        for token in self.tokens:
            if token.id == token_id:
                token.revoked_at = now


class FakeGoogleTokenVerifier(GoogleTokenVerifier):
    """テスト用のGoogle検証。"valid" で始まるトークンだけ通す"""

    def verify(self, id_token: str) -> GoogleIdentity:
        """
        偽のID Tokenを検証する
        @param id_token: str "valid-<sub>" の形なら成功
        @return GoogleIdentity: 検証結果。それ以外は UnauthorizedError
        """

        if not id_token.startswith("valid-"):
            raise UnauthorizedError("偽のID Tokenが不正")
        return GoogleIdentity(sub=id_token, name="Test User")


class FakeAccessTokenIssuer(AccessTokenIssuer):
    """テスト用のアクセストークン発行"""

    def issue(self, user_id: UUID, now: datetime) -> str:
        """
        決まった形の文字列を返す
        @param user_id: UUID 対象ユーザーのID
        @param now: datetime 発行時刻
        @return str: "access-<user_id>"
        """

        return f"access-{user_id}"


class FakeTokenHasher(TokenHasher):
    """テスト用のハッシュ化(接頭辞を付けるだけ)"""

    def hash(self, raw_token: str) -> str:
        """
        接頭辞を付けた値を返す
        @param raw_token: str 生のトークン
        @return str: "hash-<raw_token>"
        """

        return f"hash-{raw_token}"


class SequentialRefreshTokenGenerator(RefreshTokenGenerator):
    """テスト用に、呼ぶたびに別の値を返すトークン生成"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self._count = 0

    def generate(self) -> str:
        """
        連番のトークンを返す
        @param なし
        @return str: "refresh-<連番>"
        """

        self._count += 1
        return f"refresh-{self._count}"


class InMemoryPostRepository(PostRepository):
    """テスト用のメモリ上の投稿保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.posts: list[Post] = []

    def add(self, post: Post) -> None:
        """
        投稿を保存する
        @param post: Post 保存する投稿
        @return None
        """

        self.posts.append(post)

    def find_by_id(self, post_id: UUID) -> Post | None:
        """
        IDで投稿を探す(削除済みは除く)
        @param post_id: UUID 投稿のID
        @return Post | None: 見つからなければ None
        """

        return next((p for p in self.posts if p.id == post_id and p.deleted_at is None), None)

    def soft_delete(self, post_id: UUID, now: datetime) -> None:
        """
        投稿を論理削除する
        @param post_id: UUID 削除する投稿のID
        @param now: datetime 削除時刻
        @return None
        """

        for post in self.posts:
            if post.id == post_id:
                post.deleted_at = now

    def list_replies(self, parent_id: UUID, query: PageQuery) -> list[Post]:
        """
        返信を古い順に返す(削除済みは除く)
        @param parent_id: UUID 返信先の投稿のID
        @param query: PageQuery cursor より新しいものを limit 件まで
        @return list[Post]: 返信の一覧
        """

        rows = [
            p
            for p in self.posts
            if p.parent_id == parent_id
            and p.deleted_at is None
            and (query.cursor is None or p.created_at > query.cursor)
        ]
        rows.sort(key=lambda p: p.created_at)
        return rows[: query.limit]

    def list_by_authors(self, author_ids: list[UUID], query: PageQuery) -> list[Post]:
        """
        複数ユーザーの投稿(返信・削除済みを除く)を新しい順に返す
        @param author_ids: list[UUID] 投稿者のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Post]: 投稿の一覧
        """

        rows = [
            p
            for p in self.posts
            if p.author_id in author_ids
            and p.parent_id is None
            and p.deleted_at is None
            and (query.cursor is None or p.created_at < query.cursor)
        ]
        rows.sort(key=lambda p: p.created_at, reverse=True)
        return rows[: query.limit]

    def list_by_author(self, author_id: UUID, query: PageQuery) -> list[Post]:
        """
        ユーザーの投稿(返信・削除済みを除く)を新しい順に返す
        @param author_id: UUID 投稿者のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Post]: 投稿の一覧
        """

        rows = [
            p
            for p in self.posts
            if p.author_id == author_id
            and p.parent_id is None
            and p.deleted_at is None
            and (query.cursor is None or p.created_at < query.cursor)
        ]
        rows.sort(key=lambda p: p.created_at, reverse=True)
        return rows[: query.limit]


class InMemoryPhotoRepository(PhotoRepository):
    """テスト用のメモリ上の写真情報の保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.photos: list[Photo] = []

    def add(self, photo: Photo) -> None:
        """
        写真の情報を保存する
        @param photo: Photo 保存する写真の情報
        @return None
        """

        self.photos.append(photo)

    def find_by_id(self, photo_id: UUID) -> Photo | None:
        """
        IDで写真の情報を探す
        @param photo_id: UUID 写真のID
        @return Photo | None: 見つからなければ None
        """

        return next((p for p in self.photos if p.id == photo_id), None)


class InMemoryPhotoStorage(PhotoStorage):
    """テスト用のメモリ上の写真ファイル置き場"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.files: dict[str, bytes] = {}

    def save(self, storage_path: str, content: bytes) -> None:
        """
        ファイルを保存する
        @param storage_path: str 保存先の相対パス
        @param content: bytes ファイルの中身
        @return None
        """

        self.files[storage_path] = content

    def load(self, storage_path: str) -> bytes:
        """
        ファイルを読み出す
        @param storage_path: str 保存先の相対パス
        @return bytes: ファイルの中身。無ければ NotFoundError
        """

        if storage_path not in self.files:
            raise NotFoundError("写真ファイルが存在しない")
        return self.files[storage_path]


class InMemoryFollowRepository(FollowRepository):
    """テスト用のメモリ上のフォロー保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.follows: list[Follow] = []

    def add(self, follow: Follow) -> None:
        """
        フォローを保存する。既にあれば何もしない
        @param follow: Follow 保存するフォロー
        @return None
        """

        pair = (follow.follower_id, follow.followee_id)
        if any((f.follower_id, f.followee_id) == pair for f in self.follows):
            return
        self.follows.append(follow)

    def remove(self, follower_id: UUID, followee_id: UUID) -> None:
        """
        フォローを解除する
        @param follower_id: UUID フォローしている側のID
        @param followee_id: UUID フォローされている側のID
        @return None
        """

        self.follows = [
            f for f in self.follows if (f.follower_id, f.followee_id) != (follower_id, followee_id)
        ]

    def list_following(self, user_id: UUID, query: PageQuery) -> list[Follow]:
        """
        フォローしている関係を新しい順に返す
        @param user_id: UUID フォローしている側のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

        return self._pick(lambda f: f.follower_id == user_id, query)

    def list_followers(self, user_id: UUID, query: PageQuery) -> list[Follow]:
        """
        フォローされている関係を新しい順に返す
        @param user_id: UUID フォローされている側のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

        return self._pick(lambda f: f.followee_id == user_id, query)

    def list_followee_ids(self, user_id: UUID) -> list[UUID]:
        """
        フォローしている全員のIDを返す
        @param user_id: UUID フォローしている側のID
        @return list[UUID]: フォローされている側のID
        """

        return [f.followee_id for f in self.follows if f.follower_id == user_id]

    def _pick(self, condition: Callable[[Follow], bool], query: PageQuery) -> list[Follow]:
        """
        条件に合うフォローを新しい順に取り出す
        @param condition: Callable 絞り込み条件
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Follow]: フォローの一覧
        """

        rows = [
            f
            for f in self.follows
            if condition(f) and (query.cursor is None or f.created_at < query.cursor)
        ]
        rows.sort(key=lambda f: f.created_at, reverse=True)
        return rows[: query.limit]


class InMemoryReactionRepository(ReactionRepository):
    """テスト用のメモリ上のリアクション保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.reactions: list[Reaction] = []

    def add(self, reaction: Reaction) -> None:
        """
        リアクションを保存する。既にあれば何もしない
        @param reaction: Reaction 保存するリアクション
        @return None
        """

        pair = (reaction.user_id, reaction.post_id)
        if any((r.user_id, r.post_id) == pair for r in self.reactions):
            return
        self.reactions.append(reaction)

    def remove(self, user_id: UUID, post_id: UUID) -> None:
        """
        リアクションを外す
        @param user_id: UUID リアクションした人のID
        @param post_id: UUID 投稿のID
        @return None
        """

        self.reactions = [r for r in self.reactions if (r.user_id, r.post_id) != (user_id, post_id)]

    def count_by_post_ids(self, post_ids: list[UUID]) -> dict[UUID, int]:
        """
        投稿ごとのリアクション数を数える
        @param post_ids: list[UUID] 投稿のID
        @return dict[UUID, int]: 投稿ID→数
        """

        counts: dict[UUID, int] = {}
        for reaction in self.reactions:
            if reaction.post_id in post_ids:
                counts[reaction.post_id] = counts.get(reaction.post_id, 0) + 1
        return counts

    def find_reacted_post_ids(self, user_id: UUID, post_ids: list[UUID]) -> set[UUID]:
        """
        ユーザーがリアクション済みの投稿を返す
        @param user_id: UUID リアクションした人のID
        @param post_ids: list[UUID] 調べる投稿のID
        @return set[UUID]: リアクション済みの投稿ID
        """

        return {r.post_id for r in self.reactions if r.user_id == user_id and r.post_id in post_ids}


class InMemoryMessageRepository(MessageRepository):
    """テスト用のメモリ上のDM保存先"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.messages: list[Message] = []

    def add(self, message: Message) -> None:
        """
        メッセージを保存する
        @param message: Message 保存するメッセージ
        @return None
        """

        self.messages.append(message)

    def find_by_id(self, message_id: UUID) -> Message | None:
        """
        IDでメッセージを探す(削除済みは除く)
        @param message_id: UUID メッセージのID
        @return Message | None: 見つからなければ None
        """

        return next((m for m in self.messages if m.id == message_id and m.deleted_at is None), None)

    def soft_delete(self, message_id: UUID, now: datetime) -> None:
        """
        メッセージを論理削除する
        @param message_id: UUID 削除するメッセージのID
        @param now: datetime 削除時刻
        @return None
        """

        for message in self.messages:
            if message.id == message_id:
                message.deleted_at = now

    def list_between(self, user_id: UUID, peer_id: UUID, query: PageQuery) -> list[Message]:
        """
        2人の間のメッセージを新しい順に返す
        @param user_id: UUID 閲覧する本人のID
        @param peer_id: UUID 相手のID
        @param query: PageQuery cursor より古いものを limit 件まで
        @return list[Message]: メッセージの一覧
        """

        pair = {user_id, peer_id}
        rows = [
            m
            for m in self.messages
            if {m.sender_id, m.recipient_id} == pair
            and m.deleted_at is None
            and (query.cursor is None or m.created_at < query.cursor)
        ]
        rows.sort(key=lambda m: m.created_at, reverse=True)
        return rows[: query.limit]

    def list_latest_per_peer(self, user_id: UUID) -> list[Message]:
        """
        相手ごとの最新メッセージを新しい順に返す
        @param user_id: UUID 閲覧する本人のID
        @return list[Message]: 相手ごとに1件
        """

        mine = [
            m
            for m in self.messages
            if user_id in (m.sender_id, m.recipient_id) and m.deleted_at is None
        ]
        mine.sort(key=lambda m: m.created_at, reverse=True)
        latest: dict[UUID, Message] = {}
        for message in mine:
            peer_id = message.recipient_id if message.sender_id == user_id else message.sender_id
            latest.setdefault(peer_id, message)
        return list(latest.values())


def new_user(name: str, created_at: datetime) -> User:
    """
    テスト用のユーザーを作る(google_sub は名前から決める)
    @param name: str 表示名
    @param created_at: datetime 作成時刻
    @return User: ユーザー
    """

    return User(id=uuid4(), google_sub=f"sub-{name}", display_name=name, created_at=created_at)
