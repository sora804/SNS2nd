from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from app.config import ACCESS_TOKEN_MINUTES, JWT_ALGORITHM
from app.domain.errors import UnauthorizedError
from app.infra.jwt_issuer import JwtIssuer

SECRET = "test-secret"
NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def test_issue_then_verify_returns_same_user_id() -> None:
    """
    発行したJWTを検証すると、同じユーザーIDが取り出せる
    @param なし
    @return None
    """

    issuer = JwtIssuer(SECRET)
    user_id = uuid4()

    token = issuer.issue(user_id, NOW)

    assert issuer.verify(token, NOW) == user_id


def test_verify_rejects_expired_token() -> None:
    """
    有効期間を過ぎたJWTは401
    @param なし
    @return None
    """

    issuer = JwtIssuer(SECRET)
    token = issuer.issue(uuid4(), NOW)

    with pytest.raises(UnauthorizedError):
        issuer.verify(token, NOW + timedelta(minutes=ACCESS_TOKEN_MINUTES))


def test_verify_accepts_token_just_before_expiry() -> None:
    """
    期限の直前なら検証できる(境界)
    @param なし
    @return None
    """

    issuer = JwtIssuer(SECRET)
    user_id = uuid4()
    token = issuer.issue(user_id, NOW)

    just_before = NOW + timedelta(minutes=ACCESS_TOKEN_MINUTES) - timedelta(seconds=1)

    assert issuer.verify(token, just_before) == user_id


def test_verify_rejects_token_signed_with_other_secret() -> None:
    """
    別の鍵で署名されたJWTは401
    @param なし
    @return None
    """

    token = JwtIssuer("other-secret").issue(uuid4(), NOW)

    with pytest.raises(UnauthorizedError):
        JwtIssuer(SECRET).verify(token, NOW)


def test_verify_rejects_malformed_token() -> None:
    """
    JWTの形になっていない文字列は401
    @param なし
    @return None
    """

    with pytest.raises(UnauthorizedError):
        JwtIssuer(SECRET).verify("not-a-jwt", NOW)


def test_verify_rejects_token_without_expiry() -> None:
    """
    有効期限(exp)が無いJWTは401(無期限トークンを許さない)
    @param なし
    @return None
    """

    token = jwt.encode({"sub": str(uuid4())}, SECRET, algorithm=JWT_ALGORITHM)

    with pytest.raises(UnauthorizedError):
        JwtIssuer(SECRET).verify(token, NOW)


def test_verify_rejects_non_uuid_subject() -> None:
    """
    subがUUIDでないJWTは401
    @param なし
    @return None
    """

    claims = {"sub": "not-uuid", "exp": NOW + timedelta(minutes=1)}
    token = jwt.encode(claims, SECRET, algorithm=JWT_ALGORITHM)

    with pytest.raises(UnauthorizedError):
        JwtIssuer(SECRET).verify(token, NOW)
