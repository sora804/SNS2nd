from uuid import UUID

from fastapi import APIRouter, Depends, File, Response, UploadFile
from pydantic import BaseModel

from app.api.dependencies import ServiceContext, get_photo_context
from app.config import PHOTO_MAX_BYTES
from app.services.photo_service import PhotoInput, PhotoService

# 作成成功のステータス
CREATED = 201

router = APIRouter(prefix="/photos", tags=["photos"])


class PhotoIdResponse(BaseModel):
    """POST /photos のレスポンス"""

    photo_id: UUID


@router.post("", response_model=PhotoIdResponse, status_code=CREATED)
def upload_photo(
    file: UploadFile = File(...),
    ctx: ServiceContext[PhotoService] = Depends(get_photo_context),
) -> PhotoIdResponse:
    """
    写真をアップロードする(形式・サイズの検証はサービスで行う)
    @param file: UploadFile multipart の file
    @param ctx: ServiceContext[PhotoService] ログイン中のユーザー・サービス・現在時刻
    @return PhotoIdResponse: 保存した写真のID(投稿作成で指定する)
    """

    # 上限+1バイトだけ読む(巨大なファイルを丸ごとメモリに載せないため。超過は規則側で拒否)
    content = file.file.read(PHOTO_MAX_BYTES + 1)
    photo = ctx.service.upload_photo(ctx.user_id, PhotoInput(content=content), ctx.now)
    return PhotoIdResponse(photo_id=photo.id)


@router.get("/{photo_id}")
def get_photo(
    photo_id: UUID, ctx: ServiceContext[PhotoService] = Depends(get_photo_context)
) -> Response:
    """
    写真を返す(ログイン済みのみ。認可をAPIに集約するため、ボリュームを直接公開しない)
    @param photo_id: UUID 写真のID
    @param ctx: ServiceContext[PhotoService] ログイン必須の共通部品
    @return Response: 写真の中身(Content-Type は保存時に判定した形式)
    """

    result = ctx.service.get_photo(photo_id)
    return Response(content=result.content, media_type=result.photo.content_type)
