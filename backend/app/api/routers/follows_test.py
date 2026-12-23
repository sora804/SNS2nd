from uuid import uuid4

from fastapi.testclient import TestClient

from app.conftest import auth_header, login
from app.main import API_PREFIX

USERS_URL = f"{API_PREFIX}/users"


def user_id_of(client: TestClient, headers: dict[str, str]) -> str:
    """
    ログイン中のユーザーIDを取得する
    @param client: TestClient テスト用クライアント
    @param headers: dict 認証ヘッダ
    @return str: ユーザーID
    """

    return str(client.get(f"{USERS_URL}/me", headers=headers).json()["id"])


def test_follow_then_lists_show_relation(client: TestClient) -> None:
    """
    フォローすると、フォロー中とフォロワーの一覧に出る(204)
    @param client: TestClient テスト用クライアント
    @return None
    """

    me, other = auth_header(login(client, "me")), auth_header(login(client, "other"))
    me_id, other_id = user_id_of(client, me), user_id_of(client, other)

    response = client.put(f"{USERS_URL}/{other_id}/follow", headers=me)
    following = client.get(f"{USERS_URL}/{me_id}/following", headers=me).json()
    followers = client.get(f"{USERS_URL}/{other_id}/followers", headers=me).json()

    assert response.status_code == 204
    assert [u["id"] for u in following["items"]] == [other_id]
    assert [u["id"] for u in followers["items"]] == [me_id]
    assert following["next_cursor"] is None


def test_follow_twice_is_idempotent(client: TestClient) -> None:
    """
    二重にフォローしても204で、一覧は1件のまま
    @param client: TestClient テスト用クライアント
    @return None
    """

    me, other = auth_header(login(client, "me")), auth_header(login(client, "other"))
    other_id = user_id_of(client, other)

    first = client.put(f"{USERS_URL}/{other_id}/follow", headers=me)
    second = client.put(f"{USERS_URL}/{other_id}/follow", headers=me)
    followers = client.get(f"{USERS_URL}/{other_id}/followers", headers=me).json()

    assert (first.status_code, second.status_code) == (204, 204)
    assert len(followers["items"]) == 1


def test_follow_self_is_422(client: TestClient) -> None:
    """
    自分自身のフォローは422 invalid_input
    @param client: TestClient テスト用クライアント
    @return None
    """

    me = auth_header(login(client))

    response = client.put(f"{USERS_URL}/{user_id_of(client, me)}/follow", headers=me)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"


def test_follow_unknown_user_is_404_and_requires_login(client: TestClient) -> None:
    """
    存在しない相手は404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    me = auth_header(login(client))

    assert client.put(f"{USERS_URL}/{uuid4()}/follow", headers=me).status_code == 404
    assert client.put(f"{USERS_URL}/{uuid4()}/follow").status_code == 401


def test_unfollow_removes_relation_and_is_idempotent(client: TestClient) -> None:
    """
    解除でき(204)、もう一度解除しても204
    @param client: TestClient テスト用クライアント
    @return None
    """

    me, other = auth_header(login(client, "me")), auth_header(login(client, "other"))
    me_id, other_id = user_id_of(client, me), user_id_of(client, other)
    client.put(f"{USERS_URL}/{other_id}/follow", headers=me)

    first = client.delete(f"{USERS_URL}/{other_id}/follow", headers=me)
    second = client.delete(f"{USERS_URL}/{other_id}/follow", headers=me)
    following = client.get(f"{USERS_URL}/{me_id}/following", headers=me).json()

    assert (first.status_code, second.status_code) == (204, 204)
    assert following["items"] == []


def test_lists_for_unknown_user_are_404_and_require_login(client: TestClient) -> None:
    """
    存在しないユーザーの一覧は404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    me = auth_header(login(client))
    me_id = user_id_of(client, me)

    assert client.get(f"{USERS_URL}/{uuid4()}/following", headers=me).status_code == 404
    assert client.get(f"{USERS_URL}/{uuid4()}/followers", headers=me).status_code == 404
    assert client.get(f"{USERS_URL}/{me_id}/following").status_code == 401
