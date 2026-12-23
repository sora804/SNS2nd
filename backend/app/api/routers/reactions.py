from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.dependencies import ServiceContext, get_reaction_context
from app.services.reaction_service import ReactionService

# 成功時のステータス
NO_CONTENT = 204

router = APIRouter(prefix="/posts", tags=["reactions"])


@router.put("/{post_id}/reaction", status_code=NO_CONTENT)
def set_reaction(
    post_id: UUID, ctx: ServiceContext[ReactionService] = Depends(get_reaction_context)
) -> Response:
    """
    リアクションを付ける(冪等。1人1投稿に1つ)
    @param post_id: UUID 投稿のID
    @param ctx: ServiceContext[ReactionService] ログイン中のユーザー・サービス・現在時刻
    @return Response: 本文なしの204
    """

    ctx.service.set_reaction(ctx.user_id, post_id, ctx.now)
    return Response(status_code=NO_CONTENT)


@router.delete("/{post_id}/reaction", status_code=NO_CONTENT)
def remove_reaction(
    post_id: UUID, ctx: ServiceContext[ReactionService] = Depends(get_reaction_context)
) -> Response:
    """
    リアクションを外す(冪等)
    @param post_id: UUID 投稿のID
    @param ctx: ServiceContext[ReactionService] ログイン中のユーザー・サービス・現在時刻
    @return Response: 本文なしの204
    """

    ctx.service.remove_reaction(ctx.user_id, post_id)
    return Response(status_code=NO_CONTENT)
