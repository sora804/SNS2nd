from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.api.dependencies import ServiceContext, get_message_context, get_page_query
from app.api.routers.users import UserResponse, to_response
from app.domain.entities import Message
from app.domain.pagination import PageQuery
from app.services.message_service import MessageInput, MessageService

# 成功時のステータス
CREATED = 201
NO_CONTENT = 204

router = APIRouter(tags=["messages"])


class MessageResponse(BaseModel):
    """メッセージ(Message)"""

    id: UUID
    sender_id: UUID
    recipient_id: UUID
    body: str
    created_at: datetime


class ConversationResponse(BaseModel):
    """会話の一覧の1行分(Conversation)"""

    peer: UserResponse
    last_message: MessageResponse


class MessagePageResponse(BaseModel):
    """メッセージ一覧の1ページ(Page<Message>)"""

    items: list[MessageResponse]
    next_cursor: datetime | None


class SendMessageRequest(BaseModel):
    """POST /conversations/{user_id}/messages のリクエスト"""

    body: str


def to_message_response(message: Message) -> MessageResponse:
    """
    メッセージを応答の型に変換する
    @param message: Message メッセージ
    @return MessageResponse: 応答
    """

    return MessageResponse(
        id=message.id,
        sender_id=message.sender_id,
        recipient_id=message.recipient_id,
        body=message.body,
        created_at=message.created_at,
    )


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    ctx: ServiceContext[MessageService] = Depends(get_message_context),
) -> list[ConversationResponse]:
    """
    会話の一覧(相手ごとの最新メッセージ)を返す
    @param ctx: ServiceContext[MessageService] ログイン中のユーザー・サービス・現在時刻
    @return list[ConversationResponse]: 会話の一覧
    """

    return [
        ConversationResponse(
            peer=to_response(conversation.peer),
            last_message=to_message_response(conversation.last_message),
        )
        for conversation in ctx.service.list_conversations(ctx.user_id)
    ]


@router.get("/conversations/{peer_id}/messages", response_model=MessagePageResponse)
def list_messages(
    peer_id: UUID,
    query: PageQuery = Depends(get_page_query),
    ctx: ServiceContext[MessageService] = Depends(get_message_context),
) -> MessagePageResponse:
    """
    相手との履歴を新しい順に返す(自分と相手の間の分だけ)
    @param peer_id: UUID 相手のID
    @param query: PageQuery カーソルと件数
    @param ctx: ServiceContext[MessageService] ログイン中のユーザー・サービス・現在時刻
    @return MessagePageResponse: 1ページ分
    """

    page = ctx.service.list_messages(ctx.user_id, peer_id, query)
    return MessagePageResponse(
        items=[to_message_response(m) for m in page.items], next_cursor=page.next_cursor
    )


@router.post(
    "/conversations/{peer_id}/messages", response_model=MessageResponse, status_code=CREATED
)
def send_message(
    peer_id: UUID,
    body: SendMessageRequest,
    ctx: ServiceContext[MessageService] = Depends(get_message_context),
) -> MessageResponse:
    """
    DMを送信する
    @param peer_id: UUID 宛先のID
    @param body: SendMessageRequest 本文
    @param ctx: ServiceContext[MessageService] ログイン中のユーザー(送信者)・サービス・現在時刻
    @return MessageResponse: 送信したメッセージ
    """

    message = ctx.service.send_message(
        ctx.user_id, MessageInput(recipient_id=peer_id, body=body.body), ctx.now
    )
    return to_message_response(message)


@router.delete("/messages/{message_id}", status_code=NO_CONTENT)
def delete_message(
    message_id: UUID, ctx: ServiceContext[MessageService] = Depends(get_message_context)
) -> Response:
    """
    DMを削除する(送信者のみ、送信から24時間以内)
    @param message_id: UUID 削除するメッセージのID
    @param ctx: ServiceContext[MessageService] ログイン中のユーザー・サービス・現在時刻
    @return Response: 本文なしの204
    """

    ctx.service.delete_message(message_id, ctx.user_id, ctx.now)
    return Response(status_code=NO_CONTENT)
