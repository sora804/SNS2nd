from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import ENV_DATABASE_URL, ENV_GOOGLE_CLIENT_ID, ENV_JWT_SECRET, ENV_PHOTO_DIR
from app.main import API_PREFIX, build_app


def test_build_app_assembles_real_components(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """
    環境変数があれば、本物の部品でアプリが組み立てられ、不正なID Tokenには401を返す
    @param monkeypatch: pytest.MonkeyPatch 環境変数の差し替え用
    @param tmp_path: Path 写真の保存先に使う一時ディレクトリ
    @return None
    """

    monkeypatch.setenv(ENV_DATABASE_URL, "sqlite://")
    monkeypatch.setenv(ENV_JWT_SECRET, "secret")
    monkeypatch.setenv(ENV_GOOGLE_CLIENT_ID, "client")
    monkeypatch.setenv(ENV_PHOTO_DIR, str(tmp_path))

    response = TestClient(build_app()).post(
        f"{API_PREFIX}/auth/google", json={"id_token": "broken"}
    )

    assert response.status_code == 401


def test_build_app_fails_without_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    環境変数が無ければ起動を止める
    @param monkeypatch: pytest.MonkeyPatch 環境変数の差し替え用
    @return None
    """

    monkeypatch.delenv(ENV_DATABASE_URL, raising=False)

    with pytest.raises(KeyError):
        build_app()
