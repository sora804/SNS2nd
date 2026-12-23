from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.api.dependencies import ServiceContext, get_page_query, get_post_context
from app.api.routers.users import UserResponse, to_response
from app.domain.entities import PostView
from app.domain.pagination import PageQuery
from app.services.post_service import PostInput, PostService

# 作成成功・削除成功のステータス
CREATED = 201
NO_CONTENT = 204

router = APIRouter(tags=["posts"])


class PostResponse(BaseModel):
    """投稿(Post)"""

    id: UUID
    author: UserResponse
    body: str
    photo_id: UUID | None
    parent_id: UUID | None
    reaction_count: int
    my_reaction: bool
    created_at: datetime


class PostPageResponse(BaseModel):
    """投稿一覧の1ページ(Page<Post>)"""

    items: list[PostResponse]
    next_cursor: datetime | None


class CreatePostRequest(BaseModel):
    """POST /posts のリクエスト"""

    body: str
    photo_id: UUID | None = None
    parent_id: UUID | None = None


def to_post_response(view: PostView) -> PostResponse:
    """
    投稿を応答の型に変換する
    @param view: PostView 投稿と投稿者
    @return PostResponse: 応答
    """

    return PostResponse(
        id=view.post.id,
        author=to_response(view.author),
        body=view.post.body,
        photo_id=view.post.photo_id,
        parent_id=view.post.parent_id,
        reaction_count=view.reaction_count,
        my_reaction=view.my_reaction,
        created_at=view.post.created_at,
    )


@router.post("/posts", response_model=PostResponse, status_code=CREATED)
def create_post(
    body: CreatePostRequest, ctx: ServiceContext[PostService] = Depends(get_post_context)
) -> PostResponse:
    """
    投稿を作成する
    @param body: CreatePostRequest 投稿内容
    @param ctx: ServiceContext[PostService] ログイン中のユーザー(投稿者になる)・サービス・現在時刻
    @return PostResponse: 作成した投稿
    """

    data = PostInput(body=body.body, photo_id=body.photo_id, parent_id=body.parent_id)
    view = ctx.service.create_post(ctx.user_id, data, ctx.now)
    return to_post_response(view)


@router.get("/posts/{post_id}", response_model=PostResponse)
def get_post(
    post_id: UUID, ctx: ServiceContext[PostService] = Depends(get_post_context)
) -> PostResponse:
    """
    投稿を1件返す
    @param post_id: UUID 投稿のID
    @param ctx: ServiceContext[PostService] ログイン必須の共通部品
    @return PostResponse: 投稿
    """

    return to_post_response(ctx.service.get_post(post_id, ctx.user_id))


@router.delete("/posts/{post_id}", status_code=NO_CONTENT)
def delete_post(
    post_id: UUID, ctx: ServiceContext[PostService] = Depends(get_post_context)
) -> Response:
    """
    投稿を削除する(本人のみ、投稿から24時間以内)
    @param post_id: UUID 削除する投稿のID
    @param ctx: ServiceContext[PostService] ログイン中のユーザー・サービス・現在時刻
    @return Response: 本文なしの204
    """

    ctx.service.delete_post(post_id, ctx.user_id, ctx.now)
    return Response(status_code=NO_CONTENT)


@router.get("/posts/{post_id}/replies", response_model=PostPageResponse)
def list_replies(
    post_id: UUID,
    query: PageQuery = Depends(get_page_query),
    ctx: ServiceContext[PostService] = Depends(get_post_context),
) -> PostPageResponse:
    """
    投稿への返信一覧を返す(古い順。cursor はこれより新しいもの)
    @param post_id: UUID 返信先の投稿のID
    @param query: PageQuery カーソルと件数
    @param ctx: ServiceContext[PostService] ログイン必須の共通部品
    @return PostPageResponse: 1ページ分
    """

    page = ctx.service.list_replies(post_id, query, ctx.user_id)
    return PostPageResponse(
        items=[to_post_response(view) for view in page.items], next_cursor=page.next_cursor
    )


@router.get("/users/{target_user_id}/posts", response_model=PostPageResponse)
def list_user_posts(
    target_user_id: UUID,
    query: PageQuery = Depends(get_page_query),
    ctx: ServiceContext[PostService] = Depends(get_post_context),
) -> PostPageResponse:
    """
    ユーザーの投稿一覧を返す(新しい順。limit は上限を超えたら上限として扱う)
    @param target_user_id: UUID 投稿者のID
    @param query: PageQuery カーソルと件数
    @param ctx: ServiceContext[PostService] ログイン必須の共通部品
    @return PostPageResponse: 1ページ分
    """

    page = ctx.service.list_user_posts(target_user_id, query, ctx.user_id)
    return PostPageResponse(
        items=[to_post_response(view) for view in page.items], next_cursor=page.next_cursor
    )
