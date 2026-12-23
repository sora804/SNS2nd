from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.domain.entities import Photo, PhotoFile
from app.domain.errors import NotFoundError
from app.domain.interfaces import PhotoRepository, PhotoStorage
from app.domain.photo_rules import PhotoRules


@dataclass(frozen=True)
class PhotoInput:
    """写真アップロードの入力。形式はクライアントの申告でなく中身から判定する"""

    content: bytes


class PhotoService:
    """写真のアップロードと取得を扱う"""

    def __init__(self, photos: PhotoRepository, storage: PhotoStorage) -> None:
        """
        @param photos: PhotoRepository 写真の情報の保存先
        @param storage: PhotoStorage 写真ファイルの保存先
        @return None
        """

        self._photos = photos
        self._storage = storage
        self._rules = PhotoRules()

    def upload_photo(self, owner_id: UUID, data: PhotoInput, now: datetime) -> Photo:
        """
        写真を検証して保存する
        @param owner_id: UUID アップロードした人のID
        @param data: PhotoInput ファイルの中身
        @param now: datetime 現在時刻
        @return Photo: 保存した写真の情報。形式・サイズ違反なら InvalidError
        """

        # 形式とサイズを検証する(違反なら何も保存しない)
        content_type = self._rules.identify_content_type(data.content)

        # ファイルを保存してから、情報をDBに登録する(パスはIDから作るので衝突しない)
        photo_id = uuid4()
        storage_path = f"{photo_id}{self._rules.extension_of(content_type)}"
        self._storage.save(storage_path, data.content)
        photo = Photo(
            id=photo_id,
            owner_id=owner_id,
            storage_path=storage_path,
            content_type=content_type,
            created_at=now,
        )
        self._photos.add(photo)
        return photo

    def get_photo(self, photo_id: UUID) -> PhotoFile:
        """
        写真の情報と本体を取得する
        @param photo_id: UUID 写真のID
        @return PhotoFile: 写真。存在しなければ NotFoundError
        """

        photo = self._photos.find_by_id(photo_id)
        if photo is None:
            raise NotFoundError("写真が存在しない")
        return PhotoFile(photo=photo, content=self._storage.load(photo.storage_path))
