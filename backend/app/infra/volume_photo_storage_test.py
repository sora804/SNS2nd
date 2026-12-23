from pathlib import Path

import pytest

from app.domain.errors import InvalidError, NotFoundError
from app.infra.volume_photo_storage import VolumePhotoStorage


def test_save_then_load_returns_same_bytes(tmp_path: Path) -> None:
    """
    保存したファイルを同じ中身で読み出せる(サブディレクトリも作られる)
    @param tmp_path: Path 一時ディレクトリ
    @return None
    """

    storage = VolumePhotoStorage(tmp_path)

    storage.save("sub/a.jpg", b"data")

    assert storage.load("sub/a.jpg") == b"data"
    assert (tmp_path / "sub" / "a.jpg").read_bytes() == b"data"


def test_load_raises_not_found_for_missing_file(tmp_path: Path) -> None:
    """
    存在しないファイルは NotFoundError
    @param tmp_path: Path 一時ディレクトリ
    @return None
    """

    with pytest.raises(NotFoundError):
        VolumePhotoStorage(tmp_path).load("none.jpg")


@pytest.mark.parametrize("path", ["../escape.jpg", "a/../../escape.jpg"])
def test_rejects_paths_outside_root(tmp_path: Path, path: str) -> None:
    """
    root の外を指すパスは、保存も読み出しも InvalidError(パストラバーサル対策)
    @param tmp_path: Path 一時ディレクトリ
    @param path: str root の外を指すパス
    @return None
    """

    root = tmp_path / "root"
    root.mkdir()
    storage = VolumePhotoStorage(root)

    with pytest.raises(InvalidError):
        storage.save(path, b"x")
    with pytest.raises(InvalidError):
        storage.load(path)

    assert not (tmp_path / "escape.jpg").exists()
