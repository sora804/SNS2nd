from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.config import MESSAGE_MAX_LENGTH
from app.domain.entities import Conversation, Message, User
from app.domain.errors import InvalidError, NotFoundError
from app.domain.interfaces import MessageRepository, UserRepository
from app.domain.pagination import Page, PageQuery, fetch_page
from app.domain.policies import DeletionPolicy, DeletionTarget


@dataclass(frozen=True)
class MessageInput:
    """DM送信の入力"""

    recipient_id: UUID
    body: str


class MessageService:
    """DM(1対1のメッセージ)の送信・一覧・削除を扱う"""

    def __init__(self, messages: MessageRepository, users: UserRepository) -> None:
        """
        @param messages: MessageRepository DMの保存先
        @param users: UserRepository ユーザーの保存先
        @return None
        """

        self._messages = messages
        self._users = users
        self._deletion_policy = DeletionPolicy()

    def send_message(self, sender_id: UUID, data: MessageInput, now: datetime) -> Message:
        """
        DMを送信する(承認制はなし)
        @param sender_id: UUID 送信者のID(JWTから取り出した値)
        @param data: MessageInput 宛先と本文
        @param now: datetime 現在時刻(24時間の起点になる)
        @return Message: 送信したメッセージ。宛先がいなければ NotFoundError、
            本文が不正・自分宛なら InvalidError
        """

        # 宛先の存在と、本文・宛先の規則を確認する
        if self._users.find_by_id(data.recipient_id) is None:
            raise NotFoundError("宛先のユーザーが存在しない")
        if data.recipient_id == sender_id:
            raise InvalidError("自分宛には送れない")
        body = data.body.strip()
        if not body:
            raise InvalidError("本文が空")
        if len(body) > MESSAGE_MAX_LENGTH:
            raise InvalidError("本文が長すぎる")

        message = Message(
            id=uuid4(),
            sender_id=sender_id,
            recipient_id=data.recipient_id,
            body=body,
            created_at=now,
        )
        self._messages.add(message)
        return message

    def list_conversations(self, user_id: UUID) -> list[Conversation]:
        """
        会話の一覧(相手ごとの最新メッセージ。新しい順)
        @param user_id: UUID 閲覧する本人のID
        @return list[Conversation]: 会話の一覧
        """

        return [
            Conversation(peer=self._get_user(self._peer_of(message, user_id)), last_message=message)
            for message in self._messages.list_latest_per_peer(user_id)
        ]

    def list_messages(self, user_id: UUID, peer_id: UUID, query: PageQuery) -> Page[Message]:
        """
        相手との履歴を新しい順に取得する(当事者の分だけが取得される)
        @param user_id: UUID 閲覧する本人のID
        @param peer_id: UUID 相手のID
        @param query: PageQuery カーソルと件数
        @return Page[Message]: 1ページ分
        """

        return fetch_page(
            lambda q: self._messages.list_between(user_id, peer_id, q),
            query,
            lambda m: m.created_at,
        )

    def delete_message(self, message_id: UUID, actor_id: UUID, now: datetime) -> None:
        """
        DMを削除する(送信者のみ、送信から24時間以内)
        @param message_id: UUID 削除するメッセージのID
        @param actor_id: UUID 削除しようとしている人のID
        @param now: datetime 現在時刻
        @return None: 不在なら NotFoundError、送信者以外なら ForbiddenError、
            24時間超なら ExpiredError
        """

        message = self._messages.find_by_id(message_id)
        if message is None:
            raise NotFoundError("メッセージが存在しない")
        self._deletion_policy.ensure_deletable(
            DeletionTarget(owner_id=message.sender_id, created_at=message.created_at),
            actor_id,
            now,
        )
        self._messages.soft_delete(message_id, now)

    @staticmethod
    def _peer_of(message: Message, user_id: UUID) -> UUID:
        """
        メッセージの、自分でない側のIDを返す
        @param message: Message メッセージ
        @param user_id: UUID 自分のID
        @return UUID: 相手のID
        """

        return message.recipient_id if message.sender_id == user_id else message.sender_id

    def _get_user(self, user_id: UUID) -> User:
        """
        ユーザーを取得する
        @param user_id: UUID ユーザーのID
        @return User: ユーザー。存在しなければ NotFoundError
        """

        user = self._users.find_by_id(user_id)
        if user is None:
            raise NotFoundError("ユーザーが存在しない")
        return user
