from datetime import datetime
from uuid import UUID

from app.domain.entities import Reaction
from app.domain.errors import NotFoundError
from app.domain.interfaces import PostRepository, ReactionRepository


class ReactionService:
    """リアクション(いいね)を付ける・外す"""

    def __init__(self, posts: PostRepository, reactions: ReactionRepository) -> None:
        """
        @param posts: PostRepository 投稿の保存先(存在確認)
        @param reactions: ReactionRepository リアクションの保存先
        @return None
        """

        self._posts = posts
        self._reactions = reactions

    def set_reaction(self, user_id: UUID, post_id: UUID, now: datetime) -> None:
        """
        リアクションを付ける。既に付いていれば何もしない(冪等)
        @param user_id: UUID リアクションする人のID
        @param post_id: UUID 投稿のID
        @param now: datetime 現在時刻
        @return None: 投稿が存在しない・削除済みなら NotFoundError
        """

        if self._posts.find_by_id(post_id) is None:
            raise NotFoundError("投稿が存在しない")
        self._reactions.add(Reaction(user_id=user_id, post_id=post_id, created_at=now))

    def remove_reaction(self, user_id: UUID, post_id: UUID) -> None:
        """
        リアクションを外す。付いていなくても何もしない(冪等)
        @param user_id: UUID リアクションした人のID
        @param post_id: UUID 投稿のID
        @return None
        """

        self._reactions.remove(user_id, post_id)
