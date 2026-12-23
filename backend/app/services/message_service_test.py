from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.config import DELETABLE_HOURS, MESSAGE_MAX_LENGTH
from app.domain.entities import Message
from app.domain.errors import ExpiredError, ForbiddenError, InvalidError, NotFoundError
from app.domain.pagination import PageQuery
from app.services.fakes import InMemoryMessageRepository, InMemoryUserRepository, new_user
from app.services.message_service import MessageInput, MessageService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


class Environment:
    """サービスと偽の保存先、ユーザー3人の組"""

    def __init__(self) -> None:
        """
        @param なし
        @return None
        """

        self.users = InMemoryUserRepository()
        self.messages = InMemoryMessageRepository()
        self.alice, self.bob, self.carol = (new_user(n, NOW) for n in ("a", "b", "c"))
        self.users.users.extend([self.alice, self.bob, self.carol])
        self.service = MessageService(self.messages, self.users)


def test_send_message_saves() -> None:
    """
    DMを送信でき、前後の空白は取り除かれる
    @param なし
    @return None
    """

    env = Environment()

    message = env.service.send_message(env.alice.id, MessageInput(env.bob.id, " hi "), NOW)

    assert (message.sender_id, message.recipient_id, message.body) == (
        env.alice.id,
        env.bob.id,
        "hi",
    )
    assert env.messages.messages == [message]


@pytest.mark.parametrize(
    "body", ["", "  ", "a" * (MESSAGE_MAX_LENGTH + 1)], ids=["empty", "blank", "too-long"]
)
def test_send_message_rejects_invalid_body(body: str) -> None:
    """
    空・長すぎる本文は InvalidError で、保存されない
    @param body: str 不正な本文
    @return None
    """

    env = Environment()

    with pytest.raises(InvalidError):
        env.service.send_message(env.alice.id, MessageInput(env.bob.id, body), NOW)

    assert env.messages.messages == []


def test_send_message_body_length_boundary() -> None:
    """
    上限ちょうどの本文は送れる(境界)
    @param なし
    @return None
    """

    env = Environment()

    env.service.send_message(env.alice.id, MessageInput(env.bob.id, "a" * MESSAGE_MAX_LENGTH), NOW)

    assert len(env.messages.messages) == 1


def test_send_message_rejects_unknown_recipient_and_self() -> None:
    """
    存在しない宛先は NotFoundError、自分宛は InvalidError
    @param なし
    @return None
    """

    env = Environment()

    with pytest.raises(NotFoundError):
        env.service.send_message(env.alice.id, MessageInput(uuid4(), "hi"), NOW)
    with pytest.raises(InvalidError):
        env.service.send_message(env.alice.id, MessageInput(env.alice.id, "hi"), NOW)


def test_list_messages_only_between_parties_newest_first() -> None:
    """
    2人の間の履歴だけが新しい順に出る。第三者とのやり取りは出ない。カーソルで続きが取れる
    @param なし
    @return None
    """

    env = Environment()
    env.service.send_message(env.alice.id, MessageInput(env.bob.id, "m0"), NOW)
    env.service.send_message(
        env.bob.id, MessageInput(env.alice.id, "m1"), NOW + timedelta(minutes=1)
    )
    env.service.send_message(
        env.alice.id, MessageInput(env.carol.id, "secret"), NOW + timedelta(minutes=2)
    )

    first = env.service.list_messages(env.alice.id, env.bob.id, PageQuery(None, 1))
    second = env.service.list_messages(env.alice.id, env.bob.id, PageQuery(first.next_cursor, 1))
    outsider = env.service.list_messages(env.carol.id, env.bob.id, PageQuery(None, 10))

    assert [m.body for m in first.items] == ["m1"]
    assert [m.body for m in second.items] == ["m0"]
    assert outsider.items == []


def test_list_conversations_latest_per_peer() -> None:
    """
    会話一覧は相手ごとの最新1件で、送受信のどちらも含み、新しい順
    @param なし
    @return None
    """

    env = Environment()
    env.service.send_message(env.alice.id, MessageInput(env.bob.id, "old"), NOW)
    env.service.send_message(
        env.bob.id, MessageInput(env.alice.id, "latest-bob"), NOW + timedelta(minutes=1)
    )
    env.service.send_message(
        env.carol.id, MessageInput(env.alice.id, "from-carol"), NOW + timedelta(minutes=2)
    )

    conversations = env.service.list_conversations(env.alice.id)

    assert [(c.peer.id, c.last_message.body) for c in conversations] == [
        (env.carol.id, "from-carol"),
        (env.bob.id, "latest-bob"),
    ]


def test_list_conversations_is_empty_without_messages() -> None:
    """
    やり取りが無ければ空
    @param なし
    @return None
    """

    assert Environment().service.list_conversations(uuid4()) == []


def test_delete_message_within_24_hours_by_sender() -> None:
    """
    送信者は24時間以内なら削除でき、論理削除(deleted_at)になる
    @param なし
    @return None
    """

    env = Environment()
    message = env.service.send_message(env.alice.id, MessageInput(env.bob.id, "hi"), NOW)
    at_limit = NOW + timedelta(hours=DELETABLE_HOURS)

    env.service.delete_message(message.id, env.alice.id, at_limit)

    assert env.messages.messages[0].deleted_at == at_limit


def test_delete_message_after_24_hours_is_expired() -> None:
    """
    24時間を超えた削除は ExpiredError
    @param なし
    @return None
    """

    env = Environment()
    message = env.service.send_message(env.alice.id, MessageInput(env.bob.id, "hi"), NOW)
    late = NOW + timedelta(hours=DELETABLE_HOURS, seconds=1)

    with pytest.raises(ExpiredError):
        env.service.delete_message(message.id, env.alice.id, late)

    assert env.messages.messages[0].deleted_at is None


def test_delete_message_by_recipient_is_forbidden() -> None:
    """
    受信者でも送信者でなければ削除できない(ForbiddenError)
    @param なし
    @return None
    """

    env = Environment()
    message = env.service.send_message(env.alice.id, MessageInput(env.bob.id, "hi"), NOW)

    with pytest.raises(ForbiddenError):
        env.service.delete_message(message.id, env.bob.id, NOW)


def test_delete_message_unknown_or_deleted_is_not_found() -> None:
    """
    存在しない・削除済みのメッセージは NotFoundError
    @param なし
    @return None
    """

    env = Environment()
    message = env.service.send_message(env.alice.id, MessageInput(env.bob.id, "hi"), NOW)
    env.service.delete_message(message.id, env.alice.id, NOW)

    with pytest.raises(NotFoundError):
        env.service.delete_message(message.id, env.alice.id, NOW)
    with pytest.raises(NotFoundError):
        env.service.delete_message(uuid4(), env.alice.id, NOW)


def test_list_conversations_raises_not_found_when_peer_user_is_missing() -> None:
    """
    相手のユーザーが存在しないメッセージがあれば NotFoundError(データ不整合の検出)
    @param なし
    @return None
    """

    env = Environment()
    env.messages.add(Message(uuid4(), uuid4(), env.alice.id, "orphan", NOW))

    with pytest.raises(NotFoundError):
        env.service.list_conversations(env.alice.id)
