from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.domain.interfaces import (
    AccessTokenIssuer,
    GoogleTokenVerifier,
    PhotoStorage,
)
from app.infra.sql_repositories import (
    SqlFollowRepository,
    SqlMessageRepository,
    SqlPhotoRepository,
    SqlPostRepository,
    SqlReactionRepository,
    SqlRefreshTokenRepository,
    SqlUserRepository,
)
from app.infra.token_tools import SecureRefreshTokenGenerator, Sha256TokenHasher
from app.services.auth_service import AuthDependencies, AuthService
from app.services.follow_service import FollowService
from app.services.message_service import MessageService
from app.services.photo_service import PhotoService
from app.services.post_service import PostDependencies, PostService
from app.services.post_view_builder import PostViewBuilder
from app.services.reaction_service import ReactionService
from app.services.service_set import ServiceSet
from app.services.timeline_service import TimelineService
from app.services.user_service import UserService


@dataclass(frozen=True)
class SharedParts:
    """リクエストをまたいで使い回す部品(DBセッションに依存しないもの)"""

    google_verifier: GoogleTokenVerifier
    access_issuer: AccessTokenIssuer
    photo_storage: PhotoStorage


def build_service_set(session: Session, parts: SharedParts) -> ServiceSet:
    """
    1つのDBセッションで、サービス一式を組み立てる(本番もテストも同じ組み立てを使う)
    @param session: Session このリクエスト専用のDBセッション
    @param parts: SharedParts 使い回す部品(本番は本物、テストは偽物を渡す)
    @return ServiceSet: サービス一式
    """

    # セッションに依存するリポジトリを作る
    users = SqlUserRepository(session)
    posts = SqlPostRepository(session)
    photos = SqlPhotoRepository(session)
    follows = SqlFollowRepository(session)
    reactions = SqlReactionRepository(session)

    # リポジトリと共通部品を渡して、サービスを組み立てる
    auth = AuthService(
        AuthDependencies(
            users=users,
            refresh_tokens=SqlRefreshTokenRepository(session),
            google_verifier=parts.google_verifier,
            access_issuer=parts.access_issuer,
            hasher=Sha256TokenHasher(),
            generator=SecureRefreshTokenGenerator(),
        )
    )
    return ServiceSet(
        auth=auth,
        users=UserService(users, photos),
        posts=PostService(PostDependencies(posts, users, photos, reactions)),
        photos=PhotoService(photos, parts.photo_storage),
        follows=FollowService(follows, users),
        reactions=ReactionService(posts, reactions),
        timeline=TimelineService(posts, follows, PostViewBuilder(users, reactions)),
        messages=MessageService(SqlMessageRepository(session), users),
    )
