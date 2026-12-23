from datetime import datetime

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from app.api.dependencies import get_auth_service, get_now
from app.services.auth_service import AuthService

# ログアウト成功時のステータス
NO_CONTENT = 204

router = APIRouter(prefix="/auth", tags=["auth"])


class GoogleLoginRequest(BaseModel):
    """POST /auth/google のリクエスト"""

    id_token: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    """POST /auth/refresh と /auth/logout のリクエスト"""

    refresh_token: str = Field(min_length=1)


class TokenPairResponse(BaseModel):
    """トークンの組(TokenPair)"""

    access_token: str
    refresh_token: str


@router.post("/google", response_model=TokenPairResponse)
def login_with_google(
    body: GoogleLoginRequest,
    service: AuthService = Depends(get_auth_service),
    now: datetime = Depends(get_now),
) -> TokenPairResponse:
    """
    Google ID Tokenを検証し、JWTとリフレッシュトークンを発行する
    @param body: GoogleLoginRequest ID Tokenを含むリクエスト
    @param service: AuthService 認証のユースケース
    @param now: datetime 現在時刻
    @return TokenPairResponse: 発行したトークン
    """

    pair = service.login_with_google(body.id_token, now)
    return TokenPairResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post("/refresh", response_model=TokenPairResponse)
def refresh_tokens(
    body: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
    now: datetime = Depends(get_now),
) -> TokenPairResponse:
    """
    リフレッシュトークンで新しいトークンを発行する
    @param body: RefreshRequest リフレッシュトークンを含むリクエスト
    @param service: AuthService 認証のユースケース
    @param now: datetime 現在時刻
    @return TokenPairResponse: 新しいトークン
    """

    pair = service.refresh_tokens(body.refresh_token, now)
    return TokenPairResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post("/logout", status_code=NO_CONTENT)
def logout(
    body: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
    now: datetime = Depends(get_now),
) -> Response:
    """
    リフレッシュトークンを失効させる(冪等)
    @param body: RefreshRequest リフレッシュトークンを含むリクエスト
    @param service: AuthService 認証のユースケース
    @param now: datetime 現在時刻
    @return Response: 本文なしの204
    """

    service.logout(body.refresh_token, now)
    return Response(status_code=NO_CONTENT)
