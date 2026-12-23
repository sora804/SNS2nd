from app.config import PHOTO_MAX_BYTES
from app.domain.errors import InvalidError

JPEG_CONTENT_TYPE = "image/jpeg"
PNG_CONTENT_TYPE = "image/png"

# 先頭のバイト列(マジックナンバー)→ 形式。拡張子は偽装できるので中身で判定する
JPEG_SIGNATURE = b"\xff\xd8\xff"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# 形式 → 保存するときの拡張子
EXTENSIONS = {JPEG_CONTENT_TYPE: ".jpg", PNG_CONTENT_TYPE: ".png"}


class PhotoRules:
    """写真の規則: 形式はJPEG・PNG(先頭のバイト列で判定)、サイズは上限まで"""

    def identify_content_type(self, content: bytes) -> str:
        """
        サイズと形式を検証し、形式(Content-Type)を返す
        @param content: bytes アップロードされたファイルの中身
        @return str: "image/jpeg" または "image/png"。違反なら InvalidError
        """

        if len(content) > PHOTO_MAX_BYTES:
            raise InvalidError("写真のサイズが上限を超えている")
        if content.startswith(JPEG_SIGNATURE):
            return JPEG_CONTENT_TYPE
        if content.startswith(PNG_SIGNATURE):
            return PNG_CONTENT_TYPE
        raise InvalidError("写真の形式はJPEGかPNGのみ")

    def extension_of(self, content_type: str) -> str:
        """
        形式に対応する拡張子を返す
        @param content_type: str identify_content_type の戻り値
        @return str: ".jpg" または ".png"
        """

        return EXTENSIONS[content_type]
