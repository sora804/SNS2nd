from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import DELETABLE_HOURS, PAGE_LIMIT_MAX, POST_BODY_MAX_LENGTH
from app.conftest import auth_header, login, set_now
from app.main import API_PREFIX

POSTS_URL = f"{API_PREFIX}/posts"
ME_URL = f"{API_PREFIX}/users/me"


def create_post(client: TestClient, headers: dict[str, str], body: str = "hello") -> dict[str, str]:
    """
    投稿を作成して応答本文を返す
    @param client: TestClient テスト用クライアント
    @param headers: dict 認証ヘッダ
    @param body: str 本文
    @return dict: 作成した投稿
    """

    response = client.post(POSTS_URL, json={"body": body}, headers=headers)
    assert response.status_code == 201
    return dict(response.json())


def test_create_post_returns_201_with_author(client: TestClient) -> None:
    """
    本文のみで投稿でき、201で投稿者つきの投稿が返る
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    response = client.post(POSTS_URL, json={"body": "hello"}, headers=headers)

    assert response.status_code == 201
    assert response.json()["body"] == "hello"
    assert response.json()["author"]["id"] == client.get(ME_URL, headers=headers).json()["id"]


def test_create_post_rejects_empty_and_too_long_body(client: TestClient) -> None:
    """
    空・長すぎる本文は422 invalid_input
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    for body in ["", "  ", "a" * (POST_BODY_MAX_LENGTH + 1)]:
        response = client.post(POSTS_URL, json={"body": body}, headers=headers)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "invalid_input"


def test_create_post_requires_login_and_body(client: TestClient) -> None:
    """
    未ログインは401、本文の項目が無ければ422
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    assert client.post(POSTS_URL, json={"body": "x"}).status_code == 401
    assert client.post(POSTS_URL, json={}, headers=headers).status_code == 422


def test_get_post_returns_post_and_404_for_unknown(client: TestClient) -> None:
    """
    投稿を取得でき、存在しないIDは404 not_found、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    post = create_post(client, headers)

    found = client.get(f"{POSTS_URL}/{post['id']}", headers=headers)
    missing = client.get(f"{POSTS_URL}/{uuid4()}", headers=headers)

    assert found.status_code == 200
    assert found.json()["id"] == post["id"]
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    assert client.get(f"{POSTS_URL}/{post['id']}").status_code == 401


def test_delete_post_within_24_hours_by_author(client: TestClient) -> None:
    """
    本人は24時間以内なら削除でき(204)、以後は404
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    post = create_post(client, headers)

    deleted = client.delete(f"{POSTS_URL}/{post['id']}", headers=headers)
    again = client.get(f"{POSTS_URL}/{post['id']}", headers=headers)

    assert deleted.status_code == 204
    assert again.status_code == 404


def test_delete_post_after_24_hours_is_409(client: TestClient) -> None:
    """
    24時間を過ぎた削除は409 deletion_expired で、投稿は残る
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    post = create_post(client, headers)
    set_now(client, datetime.now(UTC) + timedelta(hours=DELETABLE_HOURS, minutes=1))
    # JWTの有効期間(15分)も過ぎるので、時刻を進めた後にログインし直す
    later_headers = auth_header(login(client))

    response = client.delete(f"{POSTS_URL}/{post['id']}", headers=later_headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "deletion_expired"
    assert client.get(f"{POSTS_URL}/{post['id']}", headers=later_headers).status_code == 200


def test_delete_other_users_post_is_403(client: TestClient) -> None:
    """
    他人の投稿の削除は403 forbidden で、投稿は残る
    @param client: TestClient テスト用クライアント
    @return None
    """

    owner = auth_header(login(client, "owner"))
    other = auth_header(login(client, "other"))
    post = create_post(client, owner)

    response = client.delete(f"{POSTS_URL}/{post['id']}", headers=other)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"
    assert client.get(f"{POSTS_URL}/{post['id']}", headers=owner).status_code == 200


def test_delete_post_unknown_is_404_and_requires_login(client: TestClient) -> None:
    """
    存在しない投稿の削除は404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    assert client.delete(f"{POSTS_URL}/{uuid4()}", headers=headers).status_code == 404
    assert client.delete(f"{POSTS_URL}/{uuid4()}").status_code == 401


def test_list_user_posts_pages_with_cursor(client: TestClient) -> None:
    """
    ユーザーの投稿が新しい順に並び、next_cursor で続きが取れる
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    user_id = client.get(ME_URL, headers=headers).json()["id"]
    base = datetime.now(UTC)
    for i in range(3):
        set_now(client, base + timedelta(minutes=i))
        create_post(client, headers, f"p{i}")
    url = f"{API_PREFIX}/users/{user_id}/posts"

    first = client.get(url, params={"limit": 2}, headers=headers).json()
    second = client.get(
        url, params={"limit": 2, "cursor": first["next_cursor"]}, headers=headers
    ).json()

    assert [p["body"] for p in first["items"]] == ["p2", "p1"]
    assert [p["body"] for p in second["items"]] == ["p0"]
    assert second["next_cursor"] is None


def test_list_user_posts_error_cases(client: TestClient) -> None:
    """
    存在しないユーザーは404、未ログインは401、limit=0 は422、上限超えは上限件数
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    user_id = client.get(ME_URL, headers=headers).json()["id"]
    url = f"{API_PREFIX}/users/{user_id}/posts"

    assert client.get(f"{API_PREFIX}/users/{uuid4()}/posts", headers=headers).status_code == 404
    assert client.get(url).status_code == 401
    assert client.get(url, params={"limit": 0}, headers=headers).status_code == 422
    assert client.get(url, params={"limit": PAGE_LIMIT_MAX * 5}, headers=headers).status_code == 200


def test_reply_flow_creates_lists_and_validates_parent(client: TestClient) -> None:
    """
    parent_id で返信でき、返信一覧に古い順で出る。存在しない親は404、親の一覧は404
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    parent = create_post(client, headers, "parent")
    base = datetime.now(UTC)
    for i in range(2):
        set_now(client, base + timedelta(minutes=i + 1))
        reply = client.post(
            POSTS_URL, json={"body": f"r{i}", "parent_id": parent["id"]}, headers=headers
        )
        assert reply.status_code == 201
        assert reply.json()["parent_id"] == parent["id"]

    first = client.get(f"{POSTS_URL}/{parent['id']}/replies", params={"limit": 1}, headers=headers)
    second = client.get(
        f"{POSTS_URL}/{parent['id']}/replies",
        params={"limit": 1, "cursor": first.json()["next_cursor"]},
        headers=headers,
    )
    unknown_parent = client.post(
        POSTS_URL, json={"body": "r", "parent_id": str(uuid4())}, headers=headers
    )
    unknown_replies = client.get(f"{POSTS_URL}/{uuid4()}/replies", headers=headers)

    assert [p["body"] for p in first.json()["items"]] == ["r0"]
    assert [p["body"] for p in second.json()["items"]] == ["r1"]
    assert second.json()["next_cursor"] is None
    assert unknown_parent.status_code == 404
    assert unknown_replies.status_code == 404
    assert client.get(f"{POSTS_URL}/{parent['id']}/replies").status_code == 401
