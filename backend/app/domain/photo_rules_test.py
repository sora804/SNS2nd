import pytest

from app.config import PHOTO_MAX_BYTES
from app.domain.errors import InvalidError
from app.domain.photo_rules import (
    JPEG_CONTENT_TYPE,
    JPEG_SIGNATURE,
    PNG_CONTENT_TYPE,
    PNG_SIGNATURE,
    PhotoRules,
)


def test_identifies_jpeg_and_png_by_leading_bytes() -> None:
    """
    先頭のバイト列でJPEG・PNGと判定する
    @param なし
    @return None
    """

    rules = PhotoRules()

    assert rules.identify_content_type(JPEG_SIGNATURE + b"data") == JPEG_CONTENT_TYPE
    assert rules.identify_content_type(PNG_SIGNATURE + b"data") == PNG_CONTENT_TYPE


@pytest.mark.parametrize("content", [b"", b"GIF89a....", b"not an image", b"\xff\xd8"])
def test_rejects_other_formats_and_empty(content: bytes) -> None:
    """
    JPEG・PNG以外、空、先頭が不完全なものは InvalidError
    @param content: bytes 不正な中身
    @return None
    """

    with pytest.raises(InvalidError):
        PhotoRules().identify_content_type(content)


def test_size_limit_boundary() -> None:
    """
    上限ちょうどは通り、1バイト超えると InvalidError(境界)
    @param なし
    @return None
    """

    exact = JPEG_SIGNATURE + b"0" * (PHOTO_MAX_BYTES - len(JPEG_SIGNATURE))

    assert PhotoRules().identify_content_type(exact) == JPEG_CONTENT_TYPE
    with pytest.raises(InvalidError):
        PhotoRules().identify_content_type(exact + b"0")


def test_extension_of_matches_content_type() -> None:
    """
    形式に応じた拡張子を返す
    @param なし
    @return None
    """

    rules = PhotoRules()

    assert rules.extension_of(JPEG_CONTENT_TYPE) == ".jpg"
    assert rules.extension_of(PNG_CONTENT_TYPE) == ".png"
