from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.conftest import auth_header, login, set_now
from app.main import API_PREFIX

POSTS_URL = f"{API_PREFIX}/posts"
TIMELINE_URL = f"{API_PREFIX}/timeline"


def user_id_of(client: TestClient, headers: dict[str, str]) -> str:
    """
    ログイン中のユーザーIDを取得する
    @param client: TestClient テスト用クライアント
    @param headers: dict 認証ヘッダ
    @return str: ユーザーID
    """

    return str(client.get(f"{API_PREFIX}/users/me", headers=headers).json()["id"])


def test_timeline_shows_followed_posts_only_and_pages(client: TestClient) -> None:
    """
    フォロー中の人の投稿だけが新しい順に出て、返信は出ず、カーソルで続きが取れる
    @param client: TestClient テスト用クライアント
    @return None
    """

    me, friend = auth_header(login(client, "me")), auth_header(login(client, "friend"))
    stranger = auth_header(login(client, "stranger"))
    client.put(f"{API_PREFIX}/users/{user_id_of(client, friend)}/follow", headers=me)
    base = datetime.now(UTC)
    post_ids = []
    for i in range(3):
        set_now(client, base + timedelta(minutes=i))
        response = client.post(POSTS_URL, json={"body": f"p{i}"}, headers=friend)
        post_ids.append(response.json()["id"])
    client.post(POSTS_URL, json={"body": "stranger"}, headers=stranger)
    client.post(POSTS_URL, json={"body": "reply", "parent_id": post_ids[0]}, headers=friend)

    first = client.get(TIMELINE_URL, params={"limit": 2}, headers=me).json()
    second = client.get(
        TIMELINE_URL, params={"limit": 2, "cursor": first["next_cursor"]}, headers=me
    ).json()

    assert [p["body"] for p in first["items"]] == ["p2", "p1"]
    assert [p["body"] for p in second["items"]] == ["p0"]
    assert second["next_cursor"] is None


def test_timeline_is_empty_without_follows_and_requires_login(client: TestClient) -> None:
    """
    誰もフォローしていなければ空、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    response = client.get(TIMELINE_URL, headers=headers)

    assert response.status_code == 200
    assert response.json() == {"items": [], "next_cursor": None}
    assert client.get(TIMELINE_URL).status_code == 401


def test_timeline_validates_limit(client: TestClient) -> None:
    """
    limit が0以下は422
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    assert client.get(TIMELINE_URL, params={"limit": 0}, headers=headers).status_code == 422
