from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import BIO_MAX_LENGTH, DISPLAY_NAME_MAX_LENGTH
from app.conftest import auth_header, login
from app.main import API_PREFIX

ME_URL = f"{API_PREFIX}/users/me"


def test_get_me_returns_own_info_without_google_sub(client: TestClient) -> None:
    """
    自分の情報が取得でき、google_sub は含まれない
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    response = client.get(ME_URL, headers=headers)

    assert response.status_code == 200
    assert response.json()["display_name"] == "Test User"
    assert "google_sub" not in response.json()


def test_get_me_requires_login(client: TestClient) -> None:
    """
    ログインしていなければ401
    @param client: TestClient テスト用クライアント
    @return None
    """

    assert client.get(ME_URL).status_code == 401


def test_get_user_returns_other_user(client: TestClient) -> None:
    """
    ログイン済みなら他人の情報を見られる
    @param client: TestClient テスト用クライアント
    @return None
    """

    other_id = client.get(ME_URL, headers=auth_header(login(client, "other"))).json()["id"]
    headers = auth_header(login(client, "me"))

    response = client.get(f"{API_PREFIX}/users/{other_id}", headers=headers)

    assert response.status_code == 200
    assert response.json()["id"] == other_id


def test_get_user_unknown_id_is_404(client: TestClient) -> None:
    """
    存在しないIDは404 not_found
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    response = client.get(f"{API_PREFIX}/users/{uuid4()}", headers=headers)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_get_user_requires_login(client: TestClient) -> None:
    """
    ログインなしで他人の情報は見られない(401)
    @param client: TestClient テスト用クライアント
    @return None
    """

    assert client.get(f"{API_PREFIX}/users/{uuid4()}").status_code == 401


def test_get_user_with_malformed_id_is_422(client: TestClient) -> None:
    """
    UUIDでないIDは422
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    assert client.get(f"{API_PREFIX}/users/abc", headers=headers).status_code == 422


def test_patch_me_updates_only_given_fields(client: TestClient) -> None:
    """
    指定した項目だけが更新され、他は変わらない
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    client.patch(ME_URL, json={"bio": "hello"}, headers=headers)

    response = client.patch(ME_URL, json={"display_name": "Taro"}, headers=headers)

    assert response.status_code == 200
    assert response.json()["display_name"] == "Taro"
    assert response.json()["bio"] == "hello"
    assert client.get(ME_URL, headers=headers).json()["display_name"] == "Taro"


def test_patch_me_does_not_change_other_users(client: TestClient) -> None:
    """
    更新できるのは自分だけで、他人のプロフィールは変わらない
    @param client: TestClient テスト用クライアント
    @return None
    """

    other_headers = auth_header(login(client, "other"))
    my_headers = auth_header(login(client, "me"))

    client.patch(ME_URL, json={"display_name": "Changed"}, headers=my_headers)

    assert client.get(ME_URL, headers=other_headers).json()["display_name"] == "Test User"


def test_patch_me_requires_login(client: TestClient) -> None:
    """
    ログインなしの更新は401
    @param client: TestClient テスト用クライアント
    @return None
    """

    assert client.patch(ME_URL, json={"bio": "x"}).status_code == 401


def test_patch_me_rejects_invalid_input(client: TestClient) -> None:
    """
    空の表示名・長すぎる値は422 invalid_input
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    bodies = [
        {"display_name": "  "},
        {"display_name": "a" * (DISPLAY_NAME_MAX_LENGTH + 1)},
        {"bio": "a" * (BIO_MAX_LENGTH + 1)},
    ]

    for body in bodies:
        response = client.patch(ME_URL, json=body, headers=headers)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "invalid_input"
