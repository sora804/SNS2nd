from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import DELETABLE_HOURS
from app.conftest import auth_header, login, set_now
from app.main import API_PREFIX

CONVERSATIONS_URL = f"{API_PREFIX}/conversations"
MESSAGES_URL = f"{API_PREFIX}/messages"


def user_id_of(client: TestClient, headers: dict[str, str]) -> str:
    """
    ログイン中のユーザーIDを取得する
    @param client: TestClient テスト用クライアント
    @param headers: dict 認証ヘッダ
    @return str: ユーザーID
    """

    return str(client.get(f"{API_PREFIX}/users/me", headers=headers).json()["id"])


def send(client: TestClient, headers: dict[str, str], to_id: str) -> dict[str, str]:
    """
    本文 "hello" のDMを送信して応答本文を返す
    @param client: TestClient テスト用クライアント
    @param headers: dict 送信者の認証ヘッダ
    @param to_id: str 宛先のID
    @return dict: 送信したメッセージ
    """

    response = client.post(
        f"{CONVERSATIONS_URL}/{to_id}/messages", json={"body": "hello"}, headers=headers
    )
    assert response.status_code == 201
    return dict(response.json())


def test_send_then_both_parties_see_history_and_conversation(client: TestClient) -> None:
    """
    送ったDMを、送信者・受信者の両方が履歴と会話一覧で見られる
    @param client: TestClient テスト用クライアント
    @return None
    """

    alice, bob = auth_header(login(client, "alice")), auth_header(login(client, "bob"))
    alice_id, bob_id = user_id_of(client, alice), user_id_of(client, bob)

    message = send(client, alice, bob_id)
    history = client.get(f"{CONVERSATIONS_URL}/{alice_id}/messages", headers=bob).json()
    conversations = client.get(CONVERSATIONS_URL, headers=bob).json()

    assert message["sender_id"] == alice_id
    assert [m["body"] for m in history["items"]] == ["hello"]
    assert conversations[0]["peer"]["id"] == alice_id
    assert conversations[0]["last_message"]["body"] == "hello"


def test_third_party_cannot_see_messages(client: TestClient) -> None:
    """
    当事者以外には履歴も会話一覧も見えない
    @param client: TestClient テスト用クライアント
    @return None
    """

    alice, bob = auth_header(login(client, "alice")), auth_header(login(client, "bob"))
    carol = auth_header(login(client, "carol"))
    alice_id, bob_id = user_id_of(client, alice), user_id_of(client, bob)
    send(client, alice, bob_id)

    history = client.get(f"{CONVERSATIONS_URL}/{alice_id}/messages", headers=carol).json()
    peer_history = client.get(f"{CONVERSATIONS_URL}/{bob_id}/messages", headers=carol).json()

    assert history["items"] == []
    assert peer_history["items"] == []
    assert client.get(CONVERSATIONS_URL, headers=carol).json() == []


def test_send_rejects_invalid_requests(client: TestClient) -> None:
    """
    空の本文・自分宛は422、存在しない宛先は404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    alice, bob = auth_header(login(client, "alice")), auth_header(login(client, "bob"))
    alice_id, bob_id = user_id_of(client, alice), user_id_of(client, bob)

    empty = client.post(f"{CONVERSATIONS_URL}/{bob_id}/messages", json={"body": " "}, headers=alice)
    to_self = client.post(
        f"{CONVERSATIONS_URL}/{alice_id}/messages", json={"body": "hi"}, headers=alice
    )
    unknown = client.post(
        f"{CONVERSATIONS_URL}/{uuid4()}/messages", json={"body": "hi"}, headers=alice
    )
    anonymous = client.post(f"{CONVERSATIONS_URL}/{bob_id}/messages", json={"body": "hi"})

    assert (empty.status_code, to_self.status_code) == (422, 422)
    assert unknown.status_code == 404
    assert anonymous.status_code == 401
    assert empty.json()["error"]["code"] == "invalid_input"


def test_delete_message_by_sender_within_24_hours(client: TestClient) -> None:
    """
    送信者は24時間以内に削除でき(204)、以後は履歴に出ない
    @param client: TestClient テスト用クライアント
    @return None
    """

    alice, bob = auth_header(login(client, "alice")), auth_header(login(client, "bob"))
    alice_id, bob_id = user_id_of(client, alice), user_id_of(client, bob)
    message = send(client, alice, bob_id)

    response = client.delete(f"{MESSAGES_URL}/{message['id']}", headers=alice)
    history = client.get(f"{CONVERSATIONS_URL}/{alice_id}/messages", headers=bob).json()

    assert response.status_code == 204
    assert history["items"] == []


def test_delete_message_after_24_hours_is_409(client: TestClient) -> None:
    """
    24時間を過ぎた削除は409 deletion_expired
    @param client: TestClient テスト用クライアント
    @return None
    """

    alice, bob = auth_header(login(client, "alice")), auth_header(login(client, "bob"))
    message = send(client, alice, user_id_of(client, bob))
    set_now(client, datetime.now(UTC) + timedelta(hours=DELETABLE_HOURS, minutes=1))
    # JWTの有効期間も過ぎるので、時刻を進めた後にログインし直す
    later = auth_header(login(client, "alice"))

    response = client.delete(f"{MESSAGES_URL}/{message['id']}", headers=later)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "deletion_expired"


def test_delete_message_by_recipient_is_403_and_unknown_is_404(client: TestClient) -> None:
    """
    受信者による削除は403、存在しないメッセージは404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    alice, bob = auth_header(login(client, "alice")), auth_header(login(client, "bob"))
    message = send(client, alice, user_id_of(client, bob))

    forbidden = client.delete(f"{MESSAGES_URL}/{message['id']}", headers=bob)
    unknown = client.delete(f"{MESSAGES_URL}/{uuid4()}", headers=alice)
    anonymous = client.delete(f"{MESSAGES_URL}/{message['id']}")

    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden"
    assert unknown.status_code == 404
    assert anonymous.status_code == 401
