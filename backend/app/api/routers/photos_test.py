from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import PHOTO_MAX_BYTES
from app.conftest import auth_header, login
from app.domain.photo_rules import JPEG_SIGNATURE, PNG_SIGNATURE
from app.main import API_PREFIX

PHOTOS_URL = f"{API_PREFIX}/photos"
POSTS_URL = f"{API_PREFIX}/posts"
ME_URL = f"{API_PREFIX}/users/me"
JPEG = JPEG_SIGNATURE + b"jpeg-body"


def upload(client: TestClient, headers: dict[str, str], content: bytes = JPEG) -> str:
    """
    写真をアップロードしてIDを返す
    @param client: TestClient テスト用クライアント
    @param headers: dict 認証ヘッダ
    @param content: bytes ファイルの中身
    @return str: 写真のID
    """

    response = client.post(PHOTOS_URL, files={"file": ("a.bin", content)}, headers=headers)
    assert response.status_code == 201
    return str(response.json()["photo_id"])


def test_upload_then_get_returns_same_bytes_and_detected_type(client: TestClient) -> None:
    """
    アップロードした写真を取得でき、Content-Type は中身から判定した形式になる
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    jpeg_id = upload(client, headers)
    png_id = upload(client, headers, PNG_SIGNATURE + b"png-body")

    jpeg = client.get(f"{PHOTOS_URL}/{jpeg_id}", headers=headers)
    png = client.get(f"{PHOTOS_URL}/{png_id}", headers=headers)

    assert jpeg.content == JPEG
    assert jpeg.headers["content-type"] == "image/jpeg"
    assert png.headers["content-type"] == "image/png"


def test_upload_rejects_wrong_format_and_empty_file(client: TestClient) -> None:
    """
    JPEG・PNG以外や空ファイルは422 invalid_input(拡張子ではなく中身で判定)
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    for content in [b"GIF89a....", b""]:
        response = client.post(
            PHOTOS_URL, files={"file": ("fake.jpg", content, "image/jpeg")}, headers=headers
        )
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "invalid_input"


def test_upload_rejects_oversize_file(client: TestClient) -> None:
    """
    サイズ上限を超えたファイルは422
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    content = JPEG_SIGNATURE + b"0" * PHOTO_MAX_BYTES

    response = client.post(PHOTOS_URL, files={"file": ("a.jpg", content)}, headers=headers)

    assert response.status_code == 422


def test_upload_without_file_is_422_and_without_login_is_401(client: TestClient) -> None:
    """
    file が無ければ422、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))

    assert client.post(PHOTOS_URL, headers=headers).status_code == 422
    assert client.post(PHOTOS_URL, files={"file": ("a.jpg", JPEG)}).status_code == 401


def test_get_photo_unknown_is_404_and_without_login_is_401(client: TestClient) -> None:
    """
    存在しない写真は404、未ログインは401
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    photo_id = upload(client, headers)

    assert client.get(f"{PHOTOS_URL}/{uuid4()}", headers=headers).status_code == 404
    assert client.get(f"{PHOTOS_URL}/{photo_id}").status_code == 401


def test_post_with_photo_returns_photo_id(client: TestClient) -> None:
    """
    アップロードした写真を添付して投稿できる
    @param client: TestClient テスト用クライアント
    @return None
    """

    headers = auth_header(login(client))
    photo_id = upload(client, headers)

    response = client.post(POSTS_URL, json={"body": "hi", "photo_id": photo_id}, headers=headers)

    assert response.status_code == 201
    assert response.json()["photo_id"] == photo_id


def test_post_with_unknown_or_other_users_photo_is_rejected(client: TestClient) -> None:
    """
    存在しない写真は404、他人の写真は403
    @param client: TestClient テスト用クライアント
    @return None
    """

    owner = auth_header(login(client, "owner"))
    other = auth_header(login(client, "other"))
    photo_id = upload(client, owner)

    unknown = client.post(POSTS_URL, json={"body": "hi", "photo_id": str(uuid4())}, headers=other)
    forbidden = client.post(POSTS_URL, json={"body": "hi", "photo_id": photo_id}, headers=other)

    assert unknown.status_code == 404
    assert forbidden.status_code == 403


def test_patch_me_sets_avatar_and_rejects_other_users_photo(client: TestClient) -> None:
    """
    自分の写真はアイコンにでき、他人の写真は403
    @param client: TestClient テスト用クライアント
    @return None
    """

    mine = auth_header(login(client, "me"))
    other = auth_header(login(client, "other"))
    my_photo = upload(client, mine)
    other_photo = upload(client, other)

    ok = client.patch(ME_URL, json={"avatar_photo_id": my_photo}, headers=mine)
    ng = client.patch(ME_URL, json={"avatar_photo_id": other_photo}, headers=mine)

    assert ok.json()["avatar_photo_id"] == my_photo
    assert ng.status_code == 403
