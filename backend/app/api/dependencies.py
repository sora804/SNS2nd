from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import PAGE_LIMIT_MAX
from app.domain.errors import UnauthorizedError
from app.domain.interfaces import AccessTokenVerifier
from app.domain.pagination import PageQuery
from app.services.auth_service import AuthService
from app.services.follow_service import FollowService
from app.services.message_service import MessageService
from app.services.photo_service import PhotoService
from app.services.post_service import PostService
from app.services.reaction_service import ReactionService
from app.services.service_set import ServiceSet
from app.services.timeline_service import TimelineService
from app.services.user_service import UserService

# リクエストごとにサービス一式を作って、終わったら後始末する関数の型
ServiceProvider = Callable[[], Iterator[ServiceSet]]

# Authorization ヘッダの取得(無い場合の応答は自前で401にするため auto_error を切る)
bearer_scheme = HTTPBearer(auto_error=False)


def get_now() -> datetime:
    """
    現在時刻(UTC)を返す。テストでは差し替える
    @param なし
    @return datetime: タイムゾーン付きの現在時刻
    """

    return datetime.now(UTC)


def get_services(request: Request) -> Iterator[ServiceSet]:
    """
    リクエスト専用のサービス一式を渡す
    @param request: Request 受け取ったリクエスト
    @return Iterator[ServiceSet]: 使い終わると後始末されるサービス一式
    """

    provider: ServiceProvider = request.app.state.service_provider
    yield from provider()


def get_auth_service(services: ServiceSet = Depends(get_services)) -> AuthService:
    """
    認証のユースケースを渡す
    @param services: ServiceSet サービス一式
    @return AuthService: 認証サービス
    """

    return services.auth


def get_user_service(services: ServiceSet = Depends(get_services)) -> UserService:
    """
    ユーザーのユースケースを渡す
    @param services: ServiceSet サービス一式
    @return UserService: ユーザーサービス
    """

    return services.users


def get_post_service(services: ServiceSet = Depends(get_services)) -> PostService:
    """
    投稿のユースケースを渡す
    @param services: ServiceSet サービス一式
    @return PostService: 投稿サービス
    """

    return services.posts


def get_photo_service(services: ServiceSet = Depends(get_services)) -> PhotoService:
    """
    写真のユースケースを渡す
    @param services: ServiceSet サービス一式
    @return PhotoService: 写真サービス
    """

    return services.photos


def get_follow_service(services: ServiceSet = Depends(get_services)) -> FollowService:
    """
    フォローのユースケースを渡す
    @param services: ServiceSet サービス一式
    @return FollowService: フォローサービス
    """

    return services.follows


def get_reaction_service(services: ServiceSet = Depends(get_services)) -> ReactionService:
    """
    リアクションのユースケースを渡す
    @param services: ServiceSet サービス一式
    @return ReactionService: リアクションサービス
    """

    return services.reactions


def get_timeline_service(services: ServiceSet = Depends(get_services)) -> TimelineService:
    """
    タイムラインのユースケースを渡す
    @param services: ServiceSet サービス一式
    @return TimelineService: タイムラインサービス
    """

    return services.timeline


def get_message_service(services: ServiceSet = Depends(get_services)) -> MessageService:
    """
    DMのユースケースを渡す
    @param services: ServiceSet サービス一式
    @return MessageService: DMサービス
    """

    return services.messages


def get_current_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    now: datetime = Depends(get_now),
) -> UUID:
    """
    Authorization: Bearer のJWTを検証して、ログイン中のユーザーIDを返す
    @param request: Request 受け取ったリクエスト(検証部品の取得に使う)
    @param credentials: HTTPAuthorizationCredentials | None Authorizationヘッダの内容
    @param now: datetime 現在時刻
    @return UUID: ユーザーID。ヘッダ無し・不正・期限切れなら UnauthorizedError
    """

    if credentials is None:
        raise UnauthorizedError("Authorizationヘッダが無い")
    verifier: AccessTokenVerifier = request.app.state.access_token_verifier
    return verifier.verify(credentials.credentials, now)


@dataclass(frozen=True)
class ServiceContext[S]:
    """APIで共通して使う、ログイン中のユーザー・サービス・現在時刻の組"""

    user_id: UUID
    service: S
    now: datetime


def get_post_context(
    user_id: UUID = Depends(get_current_user_id),
    service: PostService = Depends(get_post_service),
    now: datetime = Depends(get_now),
) -> ServiceContext[PostService]:
    """
    投稿APIの共通部品をまとめて渡す(ログイン必須)
    @param user_id: UUID ログイン中のユーザーID
    @param service: PostService 投稿のユースケース
    @param now: datetime 現在時刻
    @return ServiceContext[PostService]: 共通部品の組
    """

    return ServiceContext(user_id=user_id, service=service, now=now)


def get_photo_context(
    user_id: UUID = Depends(get_current_user_id),
    service: PhotoService = Depends(get_photo_service),
    now: datetime = Depends(get_now),
) -> ServiceContext[PhotoService]:
    """
    写真APIの共通部品をまとめて渡す(ログイン必須)
    @param user_id: UUID ログイン中のユーザーID
    @param service: PhotoService 写真のユースケース
    @param now: datetime 現在時刻
    @return ServiceContext[PhotoService]: 共通部品の組
    """

    return ServiceContext(user_id=user_id, service=service, now=now)


def get_follow_context(
    user_id: UUID = Depends(get_current_user_id),
    service: FollowService = Depends(get_follow_service),
    now: datetime = Depends(get_now),
) -> ServiceContext[FollowService]:
    """
    フォローAPIの共通部品をまとめて渡す(ログイン必須)
    @param user_id: UUID ログイン中のユーザーID
    @param service: FollowService フォローのユースケース
    @param now: datetime 現在時刻
    @return ServiceContext[FollowService]: 共通部品の組
    """

    return ServiceContext(user_id=user_id, service=service, now=now)


def get_reaction_context(
    user_id: UUID = Depends(get_current_user_id),
    service: ReactionService = Depends(get_reaction_service),
    now: datetime = Depends(get_now),
) -> ServiceContext[ReactionService]:
    """
    リアクションAPIの共通部品をまとめて渡す(ログイン必須)
    @param user_id: UUID ログイン中のユーザーID
    @param service: ReactionService リアクションのユースケース
    @param now: datetime 現在時刻
    @return ServiceContext[ReactionService]: 共通部品の組
    """

    return ServiceContext(user_id=user_id, service=service, now=now)


def get_timeline_context(
    user_id: UUID = Depends(get_current_user_id),
    service: TimelineService = Depends(get_timeline_service),
    now: datetime = Depends(get_now),
) -> ServiceContext[TimelineService]:
    """
    タイムラインAPIの共通部品をまとめて渡す(ログイン必須)
    @param user_id: UUID ログイン中のユーザーID
    @param service: TimelineService タイムラインのユースケース
    @param now: datetime 現在時刻
    @return ServiceContext[TimelineService]: 共通部品の組
    """

    return ServiceContext(user_id=user_id, service=service, now=now)


def get_message_context(
    user_id: UUID = Depends(get_current_user_id),
    service: MessageService = Depends(get_message_service),
    now: datetime = Depends(get_now),
) -> ServiceContext[MessageService]:
    """
    DM APIの共通部品をまとめて渡す(ログイン必須)
    @param user_id: UUID ログイン中のユーザーID
    @param service: MessageService DMのユースケース
    @param now: datetime 現在時刻
    @return ServiceContext[MessageService]: 共通部品の組
    """

    return ServiceContext(user_id=user_id, service=service, now=now)


def get_page_query(
    cursor: datetime | None = None,
    limit: int = Query(default=PAGE_LIMIT_MAX, ge=1),
) -> PageQuery:
    """
    一覧APIの ?cursor=&limit= を受け取る(limit の上限への丸めはサービス側)
    @param cursor: datetime | None 前のページの next_cursor
    @param limit: int 1ページの件数
    @return PageQuery: 一覧の取得条件
    """

    return PageQuery(cursor=cursor, limit=limit)
