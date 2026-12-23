from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from app.config import REFRESH_TOKEN_DAYS
from app.domain.entities import RefreshToken, TokenPair, User
from app.domain.errors import UnauthorizedError
from app.domain.interfaces import (
    AccessTokenIssuer,
    GoogleTokenVerifier,
    RefreshTokenGenerator,
    RefreshTokenRepository,
    TokenHasher,
    UserRepository,
)


@dataclass(frozen=True)
class AuthDependencies:
    """AuthServiceが使う部品。引数を3つ以内にするためにまとめる"""

    users: UserRepository
    refresh_tokens: RefreshTokenRepository
    google_verifier: GoogleTokenVerifier
    access_issuer: AccessTokenIssuer
    hasher: TokenHasher
    generator: RefreshTokenGenerator


class AuthService:
    """ログイン・トークン更新・ログアウトを扱う"""

    def __init__(self, deps: AuthDependencies) -> None:
        """
        @param deps: AuthDependencies 使う部品の一式
        @return None
        """

        self._deps = deps

    def login_with_google(self, id_token: str, now: datetime) -> TokenPair:
        """
        Google ID Tokenでログインし、トークンを発行する(初回ならユーザーを作る)
        @param id_token: str アプリが受け取ったID Token
        @param now: datetime 現在時刻
        @return TokenPair: アクセストークンとリフレッシュトークン。不正なら UnauthorizedError
        """

        # ID Tokenを検証する(不正・期限切れなら例外で止まる)
        identity = self._deps.google_verifier.verify(id_token)

        # google_sub でユーザーを探し、いなければ作る
        user = self._deps.users.find_by_google_sub(identity.sub)
        if user is None:
            user = User(
                id=uuid4(),
                google_sub=identity.sub,
                display_name=identity.name,
                created_at=now,
            )
            self._deps.users.add(user)

        return self._issue_token_pair(user.id, now)

    def refresh_tokens(self, refresh_token: str, now: datetime) -> TokenPair:
        """
        リフレッシュトークンで新しいトークンを発行し、古いものを失効させる
        @param refresh_token: str 生のリフレッシュトークン
        @param now: datetime 現在時刻
        @return TokenPair: 新しいトークン。不正・期限切れ・失効済みなら UnauthorizedError
        """

        # ハッシュで探し、存在・失効・期限を確認する
        stored = self._deps.refresh_tokens.find_by_hash(self._deps.hasher.hash(refresh_token))
        if stored is None:
            raise UnauthorizedError("リフレッシュトークンが存在しない")
        if stored.revoked_at is not None:
            raise UnauthorizedError("リフレッシュトークンは失効済み")
        if stored.expires_at <= now:
            raise UnauthorizedError("リフレッシュトークンが期限切れ")

        # 使ったトークンは失効させ、新しい組を発行する(盗まれたトークンの再利用を防ぐ)
        self._deps.refresh_tokens.revoke(stored.id, now)
        return self._issue_token_pair(stored.user_id, now)

    def logout(self, refresh_token: str, now: datetime) -> None:
        """
        リフレッシュトークンを失効させる。存在しない・失効済みでも何もしない(冪等)
        @param refresh_token: str 生のリフレッシュトークン
        @param now: datetime 現在時刻
        @return None
        """

        # 有効なトークンがあるときだけ失効させる
        stored = self._deps.refresh_tokens.find_by_hash(self._deps.hasher.hash(refresh_token))
        if stored is None or stored.revoked_at is not None:
            return
        self._deps.refresh_tokens.revoke(stored.id, now)

    def _issue_token_pair(self, user_id: UUID, now: datetime) -> TokenPair:
        """
        アクセストークンとリフレッシュトークンを発行し、後者のハッシュを保存する
        @param user_id: UUID 対象ユーザーのID
        @param now: datetime 現在時刻
        @return TokenPair: 発行したトークン
        """

        # リフレッシュトークンは生の値を返し、DBにはハッシュだけ保存する
        raw_refresh = self._deps.generator.generate()
        self._deps.refresh_tokens.add(
            RefreshToken(
                id=uuid4(),
                user_id=user_id,
                token_hash=self._deps.hasher.hash(raw_refresh),
                expires_at=now + timedelta(days=REFRESH_TOKEN_DAYS),
            )
        )
        return TokenPair(
            access_token=self._deps.access_issuer.issue(user_id, now),
            refresh_token=raw_refresh,
        )
