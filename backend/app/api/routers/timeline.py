from fastapi import APIRouter, Depends

from app.api.dependencies import ServiceContext, get_page_query, get_timeline_context
from app.api.routers.posts import PostPageResponse, to_post_response
from app.domain.pagination import PageQuery
from app.services.timeline_service import TimelineService

router = APIRouter(tags=["timeline"])


@router.get("/timeline", response_model=PostPageResponse)
def get_timeline(
    query: PageQuery = Depends(get_page_query),
    ctx: ServiceContext[TimelineService] = Depends(get_timeline_context),
) -> PostPageResponse:
    """
    フォロー中のユーザーの投稿を新しい順に返す
    @param query: PageQuery カーソルと件数
    @param ctx: ServiceContext[TimelineService] ログイン中のユーザー・サービス・現在時刻
    @return PostPageResponse: 1ページ分
    """

    page = ctx.service.get_timeline(ctx.user_id, query)
    return PostPageResponse(
        items=[to_post_response(view) for view in page.items], next_cursor=page.next_cursor
    )
