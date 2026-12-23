from uuid import UUID

from app.domain.entities import Post, PostView, User
from app.domain.errors import NotFoundError
from app.domain.interfaces import ReactionRepository, UserRepository


class PostViewBuilder:
    """投稿に、投稿者・リアクション数・閲覧者のリアクション済みかを付けて PostView にする"""

    def __init__(self, users: UserRepository, reactions: ReactionRepository) -> None:
        """
        @param users: UserRepository ユーザーの保存先(投稿者の取得)
        @param reactions: ReactionRepository リアクションの保存先(集計)
        @return None
        """

        self._users = users
        self._reactions = reactions

    def build(self, posts: list[Post], viewer_id: UUID) -> list[PostView]:
        """
        投稿の一覧を PostView の一覧にする(リアクションは投稿ごとでなくまとめて集計する)
        @param posts: list[Post] 投稿の一覧
        @param viewer_id: UUID 閲覧している人のID(my_reaction の判定に使う)
        @return list[PostView]: 同じ順序の PostView。投稿者が存在しなければ NotFoundError
        """

        # 空なら問い合わせを省く
        if not posts:
            return []

        # リアクション数と、閲覧者のリアクション済みをまとめて取得する
        post_ids = [post.id for post in posts]
        counts = self._reactions.count_by_post_ids(post_ids)
        reacted = self._reactions.find_reacted_post_ids(viewer_id, post_ids)

        # 投稿者は同じ人を何度も取得しない
        authors: dict[UUID, User] = {}
        views: list[PostView] = []
        for post in posts:
            if post.author_id not in authors:
                authors[post.author_id] = self._get_user(post.author_id)
            views.append(
                PostView(
                    post=post,
                    author=authors[post.author_id],
                    reaction_count=counts.get(post.id, 0),
                    my_reaction=post.id in reacted,
                )
            )
        return views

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
