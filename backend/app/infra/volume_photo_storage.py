from pathlib import Path

from app.domain.errors import InvalidError, NotFoundError
from app.domain.interfaces import PhotoStorage


class VolumePhotoStorage(PhotoStorage):
    """Dockerボリューム(ローカルのディレクトリ)に写真ファイルを置く"""

    def __init__(self, root: Path) -> None:
        """
        @param root: Path 保存先のディレクトリ(環境変数 PHOTO_DIR から渡す)
        @return None
        """

        self._root = root.resolve()

    def save(self, storage_path: str, content: bytes) -> None:
        """
        ファイルを保存する(必要ならディレクトリを作る)
        @param storage_path: str 保存先の相対パス
        @param content: bytes ファイルの中身
        @return None: root の外を指すパスなら InvalidError
        """

        target = self._resolve(storage_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def load(self, storage_path: str) -> bytes:
        """
        ファイルを読み出す
        @param storage_path: str 保存先の相対パス
        @return bytes: ファイルの中身。無ければ NotFoundError、root の外なら InvalidError
        """

        target = self._resolve(storage_path)
        if not target.is_file():
            raise NotFoundError("写真ファイルが存在しない")
        return target.read_bytes()

    def _resolve(self, storage_path: str) -> Path:
        """
        相対パスを絶対パスにし、root の外に出ていないか確認する(../ による抜け出しを防ぐ)
        @param storage_path: str 保存先の相対パス
        @return Path: 絶対パス。root の外なら InvalidError
        """

        target = (self._root / storage_path).resolve()
        if not target.is_relative_to(self._root):
            raise InvalidError("保存先が許可された範囲の外")
        return target
