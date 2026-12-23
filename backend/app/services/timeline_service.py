from uuid import UUID

from app.domain.entities import PostView
from app.domain.interfaces import FollowRepository, PostRepository
from app.domain.pagination import Page, PageQuery, fetch_page
from app.services.post_view_builder import PostViewBuilder


class TimelineService:
    """フォロー中のユーザーの投稿を、タイムラインとして取得する"""

    def __init__(
        self, posts: PostRepository, follows: FollowRepository, builder: PostViewBuilder
    ) -> None:
        """
        @param posts: PostRepository 投稿の保存先
        @param follows: FollowRepository フォロー関係の保存先
        @param builder: PostViewBuilder 投稿に投稿者・リアクションを付ける部品
        @return None
        """

        self._posts = posts
        self._follows = follows
        self._builder = builder

    def get_timeline(self, user_id: UUID, query: PageQuery) -> Page[PostView]:
        """
        フォロー中のユーザーの投稿を新しい順に取得する(返信・削除済み・自分の投稿は含まない)
        @param user_id: UUID タイムラインを見る人のID
        @param query: PageQuery カーソルと件数
        @return Page[PostView]: 1ページ分。誰もフォローしていなければ空
        """

        # フォローしている人がいなければ、問い合わせずに空を返す
        followee_ids = self._follows.list_followee_ids(user_id)
        if not followee_ids:
            return Page(items=[], next_cursor=None)

        page = fetch_page(
            lambda q: self._posts.list_by_authors(followee_ids, q), query, lambda p: p.created_at
        )
        return Page(items=self._builder.build(page.items, user_id), next_cursor=page.next_cursor)
