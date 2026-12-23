from collections.abc import Iterator
from datetime import datetime
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_now
from app.infra.database import Base
from app.infra.jwt_issuer import JwtIssuer
from app.main import API_PREFIX, create_app
from app.service_factory import SharedParts, build_service_set
from app.services.fakes import FakeGoogleTokenVerifier, InMemoryPhotoStorage
from app.services.service_set import ServiceSet

SECRET = "test-secret"
GOOGLE_URL = f"{API_PREFIX}/auth/google"


@pytest.fixture
def client() -> Iterator[TestClient]:
    """
    メモリ上のSQLiteと本物の部品で組んだAPIを用意する(Googleだけ偽物)
    @param なし
    @return Iterator[TestClient]: テスト用クライアント
    """

    # TestClientは別スレッドで動くので、全接続で同じメモリDBを共有させる
    engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    jwt_issuer = JwtIssuer(SECRET)
    parts = SharedParts(
        google_verifier=FakeGoogleTokenVerifier(),
        access_issuer=jwt_issuer,
        photo_storage=InMemoryPhotoStorage(),
    )

    def provide() -> Iterator[ServiceSet]:
        """
        リクエストごとにセッションを開いてサービス一式を渡す
        @param なし
        @return Iterator[ServiceSet]: サービス一式
        """

        with session_factory() as session:
            yield build_service_set(session, parts)

    with TestClient(create_app(provide, jwt_issuer)) as test_client:
        yield test_client
    engine.dispose()


def login(client: TestClient, google_sub: str = "abc") -> dict[str, str]:
    """
    偽のGoogleでログインして、トークンの組を返す
    @param client: TestClient テスト用クライアント
    @param google_sub: str ログインするユーザーを区別する値
    @return dict: access_token と refresh_token
    """

    response = client.post(GOOGLE_URL, json={"id_token": f"valid-{google_sub}"})
    assert response.status_code == 200
    return dict(response.json())


def auth_header(tokens: dict[str, str]) -> dict[str, str]:
    """
    Authorizationヘッダを作る
    @param tokens: dict login の戻り値
    @return dict: ヘッダ
    """

    return {"Authorization": f"Bearer {tokens['access_token']}"}


def set_now(client: TestClient, now: datetime) -> None:
    """
    APIが使う現在時刻を固定する(24時間の境界を再現するため)
    @param client: TestClient テスト用クライアント
    @param now: datetime 固定する時刻
    @return None
    """

    cast(FastAPI, client.app).dependency_overrides[get_now] = lambda: now
