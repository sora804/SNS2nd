from fastapi.testclient import TestClient

from app.conftest import login
from app.main import API_PREFIX

GOOGLE_URL = f"{API_PREFIX}/auth/google"
REFRESH_URL = f"{API_PREFIX}/auth/refresh"
LOGOUT_URL = f"{API_PREFIX}/auth/logout"


def test_login_returns_token_pair(client: TestClient) -> None:
    """
    正しいID Tokenでトークンの組が返る
    @param client: TestClient テスト用クライアント
    @return None
    """

    tokens = login(client)

    assert tokens["access_token"]
    assert tokens["refresh_token"]


def test_login_with_invalid_id_token_is_401(client: TestClient) -> None:
    """
    不正なID Tokenは401 unauthorized
    @param client: TestClient テスト用クライアント
    @return None
    """

    response = client.post(GOOGLE_URL, json={"id_token": "broken"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_login_with_empty_body_is_422(client: TestClient) -> None:
    """
    id_token が無い・空の入力は422 invalid_input
    @param client: TestClient テスト用クライアント
    @return None
    """

    missing = client.post(GOOGLE_URL, json={})
    empty = client.post(GOOGLE_URL, json={"id_token": ""})

    assert missing.status_code == 422
    assert empty.status_code == 422
    assert empty.json()["error"]["code"] == "invalid_input"


def test_refresh_returns_new_pair_and_rejects_old_token(client: TestClient) -> None:
    """
    更新で新しい組が返り、使った古いトークンは再利用できない
    @param client: TestClient テスト用クライアント
    @return None
    """

    old = login(client)

    response = client.post(REFRESH_URL, json={"refresh_token": old["refresh_token"]})
    reuse = client.post(REFRESH_URL, json={"refresh_token": old["refresh_token"]})

    assert response.status_code == 200
    assert response.json()["refresh_token"] != old["refresh_token"]
    assert reuse.status_code == 401


def test_refresh_with_unknown_token_is_401(client: TestClient) -> None:
    """
    存在しないリフレッシュトークンは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    response = client.post(REFRESH_URL, json={"refresh_token": "unknown"})

    assert response.status_code == 401


def test_logout_revokes_token_and_is_idempotent(client: TestClient) -> None:
    """
    ログアウトは204で、以後その更新は401。もう一度呼んでも204
    @param client: TestClient テスト用クライアント
    @return None
    """

    tokens = login(client)
    body = {"refresh_token": tokens["refresh_token"]}

    first = client.post(LOGOUT_URL, json=body)
    second = client.post(LOGOUT_URL, json=body)
    refresh = client.post(REFRESH_URL, json=body)

    assert first.status_code == 204
    assert second.status_code == 204
    assert refresh.status_code == 401
