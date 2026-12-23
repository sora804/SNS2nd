from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.dependencies import get_current_user_id, get_user_service
from app.domain.entities import User
from app.services.user_service import ProfileInput, UserService

router = APIRouter(prefix="/users", tags=["users"])


class UserResponse(BaseModel):
    """ユーザー(User)"""

    id: UUID
    display_name: str
    bio: str | None
    avatar_photo_id: UUID | None
    created_at: datetime


class UpdateProfileRequest(BaseModel):
    """PATCH /users/me のリクエスト。指定した項目だけ更新する"""

    display_name: str | None = None
    bio: str | None = None
    avatar_photo_id: UUID | None = None


def to_response(user: User) -> UserResponse:
    """
    ユーザーを応答の型に変換する(google_sub は外に出さない)
    @param user: User ユーザー
    @return UserResponse: 応答
    """

    return UserResponse(
        id=user.id,
        display_name=user.display_name,
        bio=user.bio,
        avatar_photo_id=user.avatar_photo_id,
        created_at=user.created_at,
    )


@router.get("/me", response_model=UserResponse)
def get_me(
    user_id: UUID = Depends(get_current_user_id),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    自分の情報を返す
    @param user_id: UUID ログイン中のユーザーID
    @param service: UserService ユーザーのユースケース
    @return UserResponse: 自分の情報
    """

    return to_response(service.get_user(user_id))


@router.patch("/me", response_model=UserResponse)
def update_me(
    body: UpdateProfileRequest,
    user_id: UUID = Depends(get_current_user_id),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    自分のプロフィールを更新する(対象はJWTのユーザーに限られ、他人は更新できない)
    @param body: UpdateProfileRequest 更新内容
    @param user_id: UUID ログイン中のユーザーID
    @param service: UserService ユーザーのユースケース
    @return UserResponse: 更新後の自分の情報
    """

    profile = ProfileInput(
        display_name=body.display_name, bio=body.bio, avatar_photo_id=body.avatar_photo_id
    )
    return to_response(service.update_profile(user_id, profile))


@router.get("/{target_user_id}", response_model=UserResponse)
def get_user(
    target_user_id: UUID,
    _: UUID = Depends(get_current_user_id),
    service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    指定したユーザーを返す(ログイン済みなら誰でも閲覧可)
    @param target_user_id: UUID 表示するユーザーのID
    @param _: UUID ログイン必須にするための認証(値は使わない)
    @param service: UserService ユーザーのユースケース
    @return UserResponse: ユーザー
    """

    return to_response(service.get_user(target_user_id))
