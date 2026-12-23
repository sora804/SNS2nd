from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.errors import InvalidError, NotFoundError
from app.domain.photo_rules import JPEG_CONTENT_TYPE, JPEG_SIGNATURE, PNG_SIGNATURE
from app.services.fakes import InMemoryPhotoRepository, InMemoryPhotoStorage
from app.services.photo_service import PhotoInput, PhotoService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
JPEG = JPEG_SIGNATURE + b"body"


def build() -> tuple[PhotoService, InMemoryPhotoRepository, InMemoryPhotoStorage]:
    """
    サービスと偽の保存先を作る
    @param なし
    @return tuple: サービス、写真情報の保存先、ファイル置き場
    """

    photos, storage = InMemoryPhotoRepository(), InMemoryPhotoStorage()
    return PhotoService(photos, storage), photos, storage


def test_upload_photo_saves_file_and_record() -> None:
    """
    アップロードすると、ファイルと情報の両方が保存される
    @param なし
    @return None
    """

    service, photos, storage = build()
    owner = uuid4()

    photo = service.upload_photo(owner, PhotoInput(JPEG), NOW)

    assert photo.owner_id == owner
    assert photo.content_type == JPEG_CONTENT_TYPE
    assert photo.storage_path == f"{photo.id}.jpg"
    assert storage.files[photo.storage_path] == JPEG
    assert photos.photos == [photo]


def test_upload_photo_uses_detected_type_for_extension() -> None:
    """
    PNGの中身なら拡張子は .png になる
    @param なし
    @return None
    """

    service, _, _ = build()

    photo = service.upload_photo(uuid4(), PhotoInput(PNG_SIGNATURE + b"x"), NOW)

    assert photo.storage_path.endswith(".png")


def test_upload_photo_rejects_invalid_content_without_saving() -> None:
    """
    形式違反は InvalidError で、何も保存されない
    @param なし
    @return None
    """

    service, photos, storage = build()

    with pytest.raises(InvalidError):
        service.upload_photo(uuid4(), PhotoInput(b"GIF89a"), NOW)

    assert photos.photos == []
    assert storage.files == {}


def test_get_photo_returns_info_and_content() -> None:
    """
    アップロードした写真の情報と本体を取得できる
    @param なし
    @return None
    """

    service, _, _ = build()
    photo = service.upload_photo(uuid4(), PhotoInput(JPEG), NOW)

    result = service.get_photo(photo.id)

    assert result.photo == photo
    assert result.content == JPEG


def test_get_photo_raises_not_found_for_unknown_id() -> None:
    """
    存在しないIDは NotFoundError
    @param なし
    @return None
    """

    service, _, _ = build()

    with pytest.raises(NotFoundError):
        service.get_photo(uuid4())


def test_get_photo_raises_not_found_when_file_is_missing() -> None:
    """
    情報はあるのにファイルが無い場合も NotFoundError
    @param なし
    @return None
    """

    service, _, storage = build()
    photo = service.upload_photo(uuid4(), PhotoInput(JPEG), NOW)
    storage.files.clear()

    with pytest.raises(NotFoundError):
        service.get_photo(photo.id)
