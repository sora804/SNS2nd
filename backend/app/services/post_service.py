from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.config import POST_BODY_MAX_LENGTH
from app.domain.entities import Post, PostView
from app.domain.errors import ForbiddenError, InvalidError, NotFoundError
from app.domain.interfaces import (
    PhotoRepository,
    PostRepository,
    ReactionRepository,
    UserRepository,
)
from app.domain.pagination import Page, PageQuery, fetch_page
from app.domain.policies import DeletionPolicy, DeletionTarget
from app.services.post_view_builder import PostViewBuilder


@dataclass(frozen=True)
class PostInput:
    """投稿作成の入力。parent_id を指定すると返信(スレッド)になる"""

    body: str
    photo_id: UUID | None = None
    parent_id: UUID | None = None


@dataclass(frozen=True)
class PostDependencies:
    """PostServiceが使う部品。引数を3つ以内にするためにまとめる"""

    posts: PostRepository
    users: UserRepository
    photos: PhotoRepository
    reactions: ReactionRepository


class PostService:
    """投稿の作成・取得・削除・一覧・返信を扱う"""

    def __init__(self, deps: PostDependencies) -> None:
        """
        @param deps: PostDependencies 使う部品の一式
        @return None
        """

        self._deps = deps
        self._builder = PostViewBuilder(deps.users, deps.reactions)
        self._deletion_policy = DeletionPolicy()

    def create_post(self, author_id: UUID, data: PostInput, now: datetime) -> PostView:
        """
        投稿(または返信)を作成する
        @param author_id: UUID 投稿者のID(JWTから取り出した値)
        @param data: PostInput 投稿内容
        @param now: datetime 現在時刻(作成時刻になる)
        @return PostView: 作成した投稿。本文不正なら InvalidError、
            投稿者・写真・返信先なしなら NotFoundError、他人の写真なら ForbiddenError
        """

        # 投稿者の存在と本文の規則を、保存の前に確認する
        if self._deps.users.find_by_id(author_id) is None:
            raise NotFoundError("ユーザーが存在しない")
        body = data.body.strip()
        if not body:
            raise InvalidError("本文が空")
        if len(body) > POST_BODY_MAX_LENGTH:
            raise InvalidError("本文が長すぎる")

        # 返信先・添付する写真の存在と持ち主を確認する
        self._ensure_replyable(data.parent_id)
        self._ensure_attachable(data.photo_id, author_id)

        # 保存して、投稿者とまとめて返す
        post = Post(
            id=uuid4(),
            author_id=author_id,
            body=body,
            created_at=now,
            photo_id=data.photo_id,
            parent_id=data.parent_id,
        )
        self._deps.posts.add(post)
        return self._builder.build([post], author_id)[0]

    def get_post(self, post_id: UUID, viewer_id: UUID) -> PostView:
        """
        投稿を1件取得する
        @param post_id: UUID 投稿のID
        @param viewer_id: UUID 閲覧している人のID
        @return PostView: 投稿。存在しない・削除済みなら NotFoundError
        """

        post = self._deps.posts.find_by_id(post_id)
        if post is None:
            raise NotFoundError("投稿が存在しない")
        return self._builder.build([post], viewer_id)[0]

    def delete_post(self, post_id: UUID, actor_id: UUID, now: datetime) -> None:
        """
        投稿を削除する(本人のみ、投稿から24時間以内)
        @param post_id: UUID 削除する投稿のID
        @param actor_id: UUID 削除しようとしている人のID
        @param now: datetime 現在時刻
        @return None: 不在なら NotFoundError、他人なら ForbiddenError、24時間超なら ExpiredError
        """

        post = self._deps.posts.find_by_id(post_id)
        if post is None:
            raise NotFoundError("投稿が存在しない")
        self._deletion_policy.ensure_deletable(
            DeletionTarget(owner_id=post.author_id, created_at=post.created_at), actor_id, now
        )
        self._deps.posts.soft_delete(post_id, now)

    def list_user_posts(self, user_id: UUID, query: PageQuery, viewer_id: UUID) -> Page[PostView]:
        """
        ユーザーの投稿一覧を新しい順に取得する(返信は含まない)
        @param user_id: UUID 投稿者のID
        @param query: PageQuery カーソルと件数(件数は上限に丸める)
        @param viewer_id: UUID 閲覧している人のID
        @return Page[PostView]: 1ページ分。ユーザーがいなければ NotFoundError
        """

        if self._deps.users.find_by_id(user_id) is None:
            raise NotFoundError("ユーザーが存在しない")
        page = fetch_page(
            lambda q: self._deps.posts.list_by_author(user_id, q), query, lambda p: p.created_at
        )
        return Page(items=self._builder.build(page.items, viewer_id), next_cursor=page.next_cursor)

    def list_replies(self, post_id: UUID, query: PageQuery, viewer_id: UUID) -> Page[PostView]:
        """
        投稿への返信を古い順に取得する
        @param post_id: UUID 返信先の投稿のID
        @param query: PageQuery カーソル(これより新しいもの)と件数
        @param viewer_id: UUID 閲覧している人のID
        @return Page[PostView]: 1ページ分。返信先が存在しなければ NotFoundError
        """

        if self._deps.posts.find_by_id(post_id) is None:
            raise NotFoundError("投稿が存在しない")
        page = fetch_page(
            lambda q: self._deps.posts.list_replies(post_id, q), query, lambda p: p.created_at
        )
        return Page(items=self._builder.build(page.items, viewer_id), next_cursor=page.next_cursor)

    def _ensure_replyable(self, parent_id: UUID | None) -> None:
        """
        返信先の投稿が存在するか確認する
        @param parent_id: UUID | None 返信先の投稿のID(無ければ何もしない)
        @return None: 存在しない・削除済みなら NotFoundError
        """

        if parent_id is None:
            return
        if self._deps.posts.find_by_id(parent_id) is None:
            raise NotFoundError("返信先の投稿が存在しない")

    def _ensure_attachable(self, photo_id: UUID | None, author_id: UUID) -> None:
        """
        添付する写真が存在し、投稿者自身のものか確認する
        @param photo_id: UUID | None 添付する写真のID(無ければ何もしない)
        @param author_id: UUID 投稿者のID
        @return None: 写真が無ければ NotFoundError、他人のものなら ForbiddenError
        """

        if photo_id is None:
            return
        photo = self._deps.photos.find_by_id(photo_id)
        if photo is None:
            raise NotFoundError("写真が存在しない")
        if photo.owner_id != author_id:
            raise ForbiddenError("他人の写真は添付できない")
