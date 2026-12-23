from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user_id, get_now
from app.api.errors import register_error_handlers
from app.config import ACCESS_TOKEN_MINUTES
from app.infra.jwt_issuer import JwtIssuer

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
SECRET = "test-secret"


def build_client(now: datetime) -> TestClient:
    """
    ログイン必須のAPIを持つテスト用アプリを作る
    @param now: datetime 固定する現在時刻
    @return TestClient: テスト用クライアント
    """

    app = FastAPI()
    app.state.access_token_verifier = JwtIssuer(SECRET)
    app.dependency_overrides[get_now] = lambda: now
    register_error_handlers(app)

    @app.get("/me")
    def me(user_id: UUID = Depends(get_current_user_id)) -> dict[str, str]:
        """
        ログイン中のユーザーIDを返す
        @param user_id: UUID JWTから取り出したID
        @return dict: ユーザーID
        """

        return {"user_id": str(user_id)}

    return TestClient(app)


def bearer(token: str) -> dict[str, str]:
    """
    Authorizationヘッダを作る
    @param token: str JWT
    @return dict: ヘッダ
    """

    return {"Authorization": f"Bearer {token}"}


def test_valid_token_returns_user_id() -> None:
    """
    正しいJWTならユーザーIDが取り出せる
    @param なし
    @return None
    """

    user_id = uuid4()
    token = JwtIssuer(SECRET).issue(user_id, NOW)

    response = build_client(NOW).get("/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json() == {"user_id": str(user_id)}


def test_missing_header_is_401() -> None:
    """
    Authorizationヘッダが無ければ401
    @param なし
    @return None
    """

    response = build_client(NOW).get("/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_invalid_token_is_401() -> None:
    """
    不正なJWTは401
    @param なし
    @return None
    """

    response = build_client(NOW).get("/me", headers=bearer("broken"))

    assert response.status_code == 401


def test_expired_token_is_401() -> None:
    """
    期限切れのJWTは401
    @param なし
    @return None
    """

    token = JwtIssuer(SECRET).issue(uuid4(), NOW)
    later = NOW + timedelta(minutes=ACCESS_TOKEN_MINUTES)

    response = build_client(later).get("/me", headers=bearer(token))

    assert response.status_code == 401
