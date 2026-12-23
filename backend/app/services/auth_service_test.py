from datetime import UTC, datetime, timedelta

import pytest

from app.config import REFRESH_TOKEN_DAYS
from app.domain.errors import UnauthorizedError
from app.services.auth_service import AuthDependencies, AuthService
from app.services.fakes import (
    FakeAccessTokenIssuer,
    FakeGoogleTokenVerifier,
    FakeTokenHasher,
    InMemoryRefreshTokenRepository,
    InMemoryUserRepository,
    SequentialRefreshTokenGenerator,
)

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


class Environment:
    """テストごとに作る、サービスと偽の保存先の組"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.users = InMemoryUserRepository()
        self.tokens = InMemoryRefreshTokenRepository()
        self.service = AuthService(
            AuthDependencies(
                users=self.users,
                refresh_tokens=self.tokens,
                google_verifier=FakeGoogleTokenVerifier(),
                access_issuer=FakeAccessTokenIssuer(),
                hasher=FakeTokenHasher(),
                generator=SequentialRefreshTokenGenerator(),
            )
        )


@pytest.fixture
def env() -> Environment:
    """
    テスト用の環境を作る
    @param なし
    @return Environment: サービスと偽の保存先
    """

    return Environment()


def test_login_with_google_creates_user_and_issues_tokens(env: Environment) -> None:
    """
    正しいID Tokenでユーザーが作られ、トークンが発行される
    @param env: Environment テスト環境
    @return None
    """

    pair = env.service.login_with_google("valid-abc", NOW)

    assert len(env.users.users) == 1
    assert pair.access_token == f"access-{env.users.users[0].id}"
    assert pair.refresh_token == "refresh-1"


def test_login_with_google_reuses_existing_user(env: Environment) -> None:
    """
    同じユーザーが再ログインしても、ユーザーは増えない
    @param env: Environment テスト環境
    @return None
    """

    env.service.login_with_google("valid-abc", NOW)
    env.service.login_with_google("valid-abc", NOW)

    assert len(env.users.users) == 1


def test_login_with_google_stores_only_hash_of_refresh_token(env: Environment) -> None:
    """
    DBには生のリフレッシュトークンではなくハッシュだけが入る
    @param env: Environment テスト環境
    @return None
    """

    pair = env.service.login_with_google("valid-abc", NOW)

    stored = env.tokens.tokens[0]
    assert stored.token_hash == f"hash-{pair.refresh_token}"
    assert stored.expires_at == NOW + timedelta(days=REFRESH_TOKEN_DAYS)


def test_login_with_google_rejects_invalid_id_token(env: Environment) -> None:
    """
    不正なID Tokenは401で、ユーザーもトークンも作られない
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(UnauthorizedError):
        env.service.login_with_google("broken", NOW)

    assert env.users.users == []
    assert env.tokens.tokens == []


def test_refresh_tokens_issues_new_pair_and_revokes_old(env: Environment) -> None:
    """
    更新すると新しい組が発行され、古いリフレッシュトークンは失効する
    @param env: Environment テスト環境
    @return None
    """

    first = env.service.login_with_google("valid-abc", NOW)

    second = env.service.refresh_tokens(first.refresh_token, NOW)

    assert second.refresh_token != first.refresh_token
    assert env.tokens.tokens[0].revoked_at == NOW


def test_refresh_tokens_rejects_reuse_of_old_token(env: Environment) -> None:
    """
    一度使ったリフレッシュトークンの再利用は401
    @param env: Environment テスト環境
    @return None
    """

    first = env.service.login_with_google("valid-abc", NOW)
    env.service.refresh_tokens(first.refresh_token, NOW)

    with pytest.raises(UnauthorizedError):
        env.service.refresh_tokens(first.refresh_token, NOW)


def test_refresh_tokens_rejects_unknown_token(env: Environment) -> None:
    """
    存在しないリフレッシュトークンは401
    @param env: Environment テスト環境
    @return None
    """

    with pytest.raises(UnauthorizedError):
        env.service.refresh_tokens("unknown", NOW)


def test_refresh_tokens_rejects_expired_token(env: Environment) -> None:
    """
    有効期間を過ぎたリフレッシュトークンは401
    @param env: Environment テスト環境
    @return None
    """

    first = env.service.login_with_google("valid-abc", NOW)
    expired_time = NOW + timedelta(days=REFRESH_TOKEN_DAYS)

    with pytest.raises(UnauthorizedError):
        env.service.refresh_tokens(first.refresh_token, expired_time)


def test_refresh_tokens_accepts_token_just_before_expiry(env: Environment) -> None:
    """
    期限の直前なら更新できる(境界)
    @param env: Environment テスト環境
    @return None
    """

    first = env.service.login_with_google("valid-abc", NOW)
    just_before = NOW + timedelta(days=REFRESH_TOKEN_DAYS) - timedelta(seconds=1)

    pair = env.service.refresh_tokens(first.refresh_token, just_before)

    assert pair.refresh_token != first.refresh_token


def test_logout_revokes_refresh_token(env: Environment) -> None:
    """
    ログアウトでリフレッシュトークンが失効し、更新できなくなる
    @param env: Environment テスト環境
    @return None
    """

    first = env.service.login_with_google("valid-abc", NOW)

    env.service.logout(first.refresh_token, NOW)

    assert env.tokens.tokens[0].revoked_at == NOW
    with pytest.raises(UnauthorizedError):
        env.service.refresh_tokens(first.refresh_token, NOW)


def test_logout_is_idempotent_for_unknown_and_revoked_token(env: Environment) -> None:
    """
    存在しない・失効済みのトークンでログアウトしても例外にならず、失効時刻も変わらない
    @param env: Environment テスト環境
    @return None
    """

    first = env.service.login_with_google("valid-abc", NOW)
    env.service.logout(first.refresh_token, NOW)
    later = NOW + timedelta(hours=1)

    env.service.logout("unknown", later)
    env.service.logout(first.refresh_token, later)

    assert env.tokens.tokens[0].revoked_at == NOW
