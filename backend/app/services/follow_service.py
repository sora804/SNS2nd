from datetime import datetime
from uuid import UUID

from app.domain.entities import Follow, User
from app.domain.errors import NotFoundError
from app.domain.interfaces import FollowRepository, UserRepository
from app.domain.pagination import Page, PageQuery, fetch_page
from app.domain.policies import FollowPolicy


class FollowService:
    """フォロー・解除・一覧を扱う"""

    def __init__(self, follows: FollowRepository, users: UserRepository) -> None:
        """
        @param follows: FollowRepository フォロー関係の保存先
        @param users: UserRepository ユーザーの保存先
        @return None
        """

        self._follows = follows
        self._users = users
        self._policy = FollowPolicy()

    def follow(self, follower_id: UUID, followee_id: UUID, now: datetime) -> None:
        """
        フォローする。既にフォロー済みなら何もしない(冪等)
        @param follower_id: UUID フォローする人のID
        @param followee_id: UUID フォローされる人のID
        @param now: datetime 現在時刻
        @return None: 相手がいなければ NotFoundError、自分自身なら InvalidError
        """

        # 相手の存在と、自己フォローの禁止を確認する
        if self._users.find_by_id(followee_id) is None:
            raise NotFoundError("フォロー相手が存在しない")
        self._policy.ensure_followable(follower_id, followee_id)

        self._follows.add(Follow(follower_id, followee_id, now))

    def unfollow(self, follower_id: UUID, followee_id: UUID) -> None:
        """
        フォローを解除する。フォローしていなくても何もしない(冪等)
        @param follower_id: UUID フォローしている人のID
        @param followee_id: UUID フォローされている人のID
        @return None
        """

        self._follows.remove(follower_id, followee_id)

    def list_following(self, user_id: UUID, query: PageQuery) -> Page[User]:
        """
        ユーザーがフォローしている人の一覧(フォローした新しい順)
        @param user_id: UUID 対象ユーザーのID
        @param query: PageQuery カーソルと件数
        @return Page[User]: 1ページ分。対象ユーザーがいなければ NotFoundError
        """

        self._ensure_user_exists(user_id)
        page = fetch_page(
            lambda q: self._follows.list_following(user_id, q), query, lambda f: f.created_at
        )
        return Page(
            items=[self._get_user(f.followee_id) for f in page.items],
            next_cursor=page.next_cursor,
        )

    def list_followers(self, user_id: UUID, query: PageQuery) -> Page[User]:
        """
        ユーザーをフォローしている人の一覧(フォローされた新しい順)
        @param user_id: UUID 対象ユーザーのID
        @param query: PageQuery カーソルと件数
        @return Page[User]: 1ページ分。対象ユーザーがいなければ NotFoundError
        """

        self._ensure_user_exists(user_id)
        page = fetch_page(
            lambda q: self._follows.list_followers(user_id, q), query, lambda f: f.created_at
        )
        return Page(
            items=[self._get_user(f.follower_id) for f in page.items],
            next_cursor=page.next_cursor,
        )

    def _ensure_user_exists(self, user_id: UUID) -> None:
        """
        ユーザーが存在するか確認する
        @param user_id: UUID ユーザーのID
        @return None: 存在しなければ NotFoundError
        """

        self._get_user(user_id)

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
