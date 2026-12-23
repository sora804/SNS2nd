from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.config import DELETABLE_HOURS
from app.domain.errors import ExpiredError, ForbiddenError, InvalidError


@dataclass(frozen=True)
class DeletionTarget:
    """削除対象の持ち主と作成時刻(投稿とDMで共通)"""

    owner_id: UUID
    created_at: datetime


class DeletionPolicy:
    """削除してよいかの規則: 本人のみ、作成から24時間以内"""

    def ensure_deletable(self, target: DeletionTarget, actor_id: UUID, now: datetime) -> None:
        """
        削除してよいか確認する(ちょうど24時間後までは削除できる)
        @param target: DeletionTarget 削除対象の持ち主と作成時刻
        @param actor_id: UUID 削除しようとしている人のID
        @param now: datetime 現在時刻
        @return None: 他人なら ForbiddenError、24時間超なら ExpiredError
        """

        if target.owner_id != actor_id:
            raise ForbiddenError("本人以外は削除できない")
        if now - target.created_at > timedelta(hours=DELETABLE_HOURS):
            raise ExpiredError("削除できる時間を過ぎている")


class FollowPolicy:
    """フォローの規則: 自分自身はフォローできない"""

    def ensure_followable(self, follower_id: UUID, followee_id: UUID) -> None:
        """
        フォローしてよいか確認する
        @param follower_id: UUID フォローする側のID
        @param followee_id: UUID フォローされる側のID
        @return None: 同じユーザーなら InvalidError
        """

        if follower_id == followee_id:
            raise InvalidError("自分自身はフォローできない")
