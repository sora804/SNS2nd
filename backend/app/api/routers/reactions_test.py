from uuid import uuid4

from fastapi.testclient import TestClient

from app.conftest import auth_header, login
from app.main import API_PREFIX

POSTS_URL = f"{API_PREFIX}/posts"


def create_post(client: TestClient, headers: dict[str, str]) -> str:
    """
    投稿を作成してIDを返す
    @param client: TestClient テスト用クライアント
    @param headers: dict 認証ヘッダ
    @return str: 投稿のID
    """

    return str(client.post(POSTS_URL, json={"body": "hi"}, headers=headers).json()["id"])


def test_reaction_appears_in_post_count_and_my_reaction(client: TestClient) -> None:
    """
    リアクションを付けると、数が増え、付けた本人にだけ my_reaction が true になる
    @param client: TestClient テスト用クライアント
    @return None
    """

    owner, other = auth_header(login(client, "owner")), auth_header(login(client, "other"))
    post_id = create_post(client, owner)

    response = client.put(f"{POSTS_URL}/{post_id}/reaction", headers=other)
    as_other = client.get(f"{POSTS_URL}/{post_id}", headers=other).json()
    as_owner = client.get(f"{POSTS_URL}/{post_id}", headers=owner).json()

    assert response.status_code == 204
    assert (as_other["reaction_count"], as_other["my_reaction"]) == (1, True)
    assert (as_owner["reaction_count"], as_owner["my_reaction"]) == (1, False)


def test_reaction_twice_stays_one_and_delete_removes(client: TestClient) -> None:
    """
    2回付けても1つのまま(冪等)。外すと0に戻り、外し直しも204
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    post_id = create_post(client, headers)
    url = f"{POSTS_URL}/{post_id}/reaction"

    client.put(url, headers=headers)
    second = client.put(url, headers=headers)
    count_after_set = client.get(f"{POSTS_URL}/{post_id}", headers=headers).json()["reaction_count"]
    first_delete = client.delete(url, headers=headers)
    second_delete = client.delete(url, headers=headers)
    count_after_delete = client.get(f"{POSTS_URL}/{post_id}", headers=headers).json()[
        "reaction_count"
    ]

    assert second.status_code == 204
    assert count_after_set == 1
    assert (first_delete.status_code, second_delete.status_code) == (204, 204)
    assert count_after_delete == 0


def test_reaction_to_unknown_post_is_404_and_requires_login(client: TestClient) -> None:
    """
    存在しない投稿には付けられず404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    url = f"{POSTS_URL}/{uuid4()}/reaction"

    assert client.put(url, headers=headers).status_code == 404
    assert client.put(url).status_code == 401
    assert client.delete(url).status_code == 401
