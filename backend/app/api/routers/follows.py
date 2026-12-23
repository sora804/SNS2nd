from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.api.dependencies import ServiceContext, get_follow_context, get_page_query
from app.api.routers.users import UserResponse, to_response
from app.domain.pagination import PageQuery
from app.services.follow_service import FollowService

# 成功時のステータス
NO_CONTENT = 204

router = APIRouter(prefix="/users", tags=["follows"])


class UserPageResponse(BaseModel):
    """ユーザー一覧の1ページ(Page<User>)"""

    items: list[UserResponse]
    next_cursor: datetime | None


@router.put("/{target_user_id}/follow", status_code=NO_CONTENT)
def follow(
    target_user_id: UUID, ctx: ServiceContext[FollowService] = Depends(get_follow_context)
) -> Response:
    """
    フォローする(冪等)
    @param target_user_id: UUID フォローする相手のID
    @param ctx: ServiceContext[FollowService] ログイン中のユーザー・サービス・現在時刻
    @return Response: 本文なしの204
    """

    ctx.service.follow(ctx.user_id, target_user_id, ctx.now)
    return Response(status_code=NO_CONTENT)


@router.delete("/{target_user_id}/follow", status_code=NO_CONTENT)
def unfollow(
    target_user_id: UUID, ctx: ServiceContext[FollowService] = Depends(get_follow_context)
) -> Response:
    """
    フォローを解除する(冪等)
    @param target_user_id: UUID 解除する相手のID
    @param ctx: ServiceContext[FollowService] ログイン中のユーザー・サービス・現在時刻
    @return Response: 本文なしの204
    """

    ctx.service.unfollow(ctx.user_id, target_user_id)
    return Response(status_code=NO_CONTENT)


@router.get("/{target_user_id}/following", response_model=UserPageResponse)
def list_following(
    target_user_id: UUID,
    query: PageQuery = Depends(get_page_query),
    ctx: ServiceContext[FollowService] = Depends(get_follow_context),
) -> UserPageResponse:
    """
    フォロー中の一覧を返す
    @param target_user_id: UUID 対象ユーザーのID
    @param query: PageQuery カーソルと件数
    @param ctx: ServiceContext[FollowService] ログイン必須の共通部品
    @return UserPageResponse: 1ページ分
    """

    page = ctx.service.list_following(target_user_id, query)
    return UserPageResponse(
        items=[to_response(user) for user in page.items], next_cursor=page.next_cursor
    )


@router.get("/{target_user_id}/followers", response_model=UserPageResponse)
def list_followers(
    target_user_id: UUID,
    query: PageQuery = Depends(get_page_query),
    ctx: ServiceContext[FollowService] = Depends(get_follow_context),
) -> UserPageResponse:
    """
    フォロワーの一覧を返す
    @param target_user_id: UUID 対象ユーザーのID
    @param query: PageQuery カーソルと件数
    @param ctx: ServiceContext[FollowService] ログイン必須の共通部品
    @return UserPageResponse: 1ページ分
    """

    page = ctx.service.list_followers(target_user_id, query)
    return UserPageResponse(
        items=[to_response(user) for user in page.items], next_cursor=page.next_cursor
    )
