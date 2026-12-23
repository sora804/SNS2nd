from collections.abc import Iterator
from pathlib import Path

from fastapi import FastAPI

from app.api.dependencies import ServiceProvider
from app.api.errors import register_error_handlers
from app.api.routers import auth, conversations, follows, photos, posts, reactions, timeline, users
from app.config import Settings, load_settings
from app.domain.interfaces import AccessTokenVerifier
from app.infra.database import create_session_factory
from app.infra.google_verifier import GoogleIdTokenVerifier
from app.infra.jwt_issuer import JwtIssuer
from app.infra.volume_photo_storage import VolumePhotoStorage
from app.service_factory import SharedParts, build_service_set
from app.services.service_set import ServiceSet

# APIのパスの接頭辞
API_PREFIX = "/api/v1"


def create_app(provider: ServiceProvider, verifier: AccessTokenVerifier) -> FastAPI:
    """
    部品を受け取ってFastAPIアプリを組み立てる(テストでは偽物を渡せる)
    @param provider: ServiceProvider リクエストごとにサービス一式を作る関数
    @param verifier: AccessTokenVerifier JWTの検証部品
    @return FastAPI: 組み立てたアプリ
    """

    app = FastAPI()
    app.state.service_provider = provider
    app.state.access_token_verifier = verifier
    register_error_handlers(app)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(users.router, prefix=API_PREFIX)
    app.include_router(posts.router, prefix=API_PREFIX)
    app.include_router(photos.router, prefix=API_PREFIX)
    app.include_router(follows.router, prefix=API_PREFIX)
    app.include_router(reactions.router, prefix=API_PREFIX)
    app.include_router(timeline.router, prefix=API_PREFIX)
    app.include_router(conversations.router, prefix=API_PREFIX)
    return app


def build_app() -> FastAPI:
    """
    環境変数の設定から、本物の部品でアプリを組み立てる(起動用)
    @param なし
    @return FastAPI: 起動するアプリ
    """

    settings = load_settings()
    jwt_issuer = JwtIssuer(settings.jwt_secret)
    return create_app(build_service_provider(settings, jwt_issuer), jwt_issuer)


def build_service_provider(settings: Settings, jwt_issuer: JwtIssuer) -> ServiceProvider:
    """
    DBセッションをリクエストごとに開閉するサービス供給関数を作る
    @param settings: Settings 設定値
    @param jwt_issuer: JwtIssuer JWTの発行・検証部品
    @return ServiceProvider: サービス一式を渡す関数
    """

    session_factory = create_session_factory(settings.database_url)
    parts = SharedParts(
        google_verifier=GoogleIdTokenVerifier(settings.google_client_id),
        access_issuer=jwt_issuer,
        photo_storage=VolumePhotoStorage(Path(settings.photo_dir)),
    )

    def provide() -> Iterator[ServiceSet]:
        """
        セッションを開いてサービス一式を渡し、終わったら閉じる
        @param なし
        @return Iterator[ServiceSet]: サービス一式
        """

        with session_factory() as session:
            yield build_service_set(session, parts)

    return provide
