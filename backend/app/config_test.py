import pytest

from app.config import (
    ENV_DATABASE_URL,
    ENV_GOOGLE_CLIENT_ID,
    ENV_JWT_SECRET,
    ENV_PHOTO_DIR,
    load_settings,
)


def test_load_settings_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    環境変数から設定を読める
    @param monkeypatch: pytest.MonkeyPatch 環境変数の差し替え用
    @return None
    """

    monkeypatch.setenv(ENV_DATABASE_URL, "db-url")
    monkeypatch.setenv(ENV_JWT_SECRET, "secret")
    monkeypatch.setenv(ENV_GOOGLE_CLIENT_ID, "client")
    monkeypatch.setenv(ENV_PHOTO_DIR, "photos")

    settings = load_settings()

    assert (
        settings.database_url,
        settings.jwt_secret,
        settings.google_client_id,
        settings.photo_dir,
    ) == ("db-url", "secret", "client", "photos")


def test_load_settings_fails_when_variable_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    必須の環境変数が無ければ起動を止める
    @param monkeypatch: pytest.MonkeyPatch 環境変数の差し替え用
    @return None
    """

    monkeypatch.setenv(ENV_DATABASE_URL, "db-url")
    monkeypatch.setenv(ENV_JWT_SECRET, "secret")
    monkeypatch.setenv(ENV_PHOTO_DIR, "photos")
    monkeypatch.delenv(ENV_GOOGLE_CLIENT_ID, raising=False)

    with pytest.raises(KeyError):
        load_settings()
