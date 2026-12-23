from typing import Any

import pytest
from google.oauth2 import id_token as google_id_token

from app.domain.errors import UnauthorizedError
from app.infra.google_verifier import GoogleIdTokenVerifier

CLIENT_ID = "client-id"


def patch_verify(monkeypatch: pytest.MonkeyPatch, result: dict[str, Any] | Exception) -> None:
    """
    google-auth の検証関数を偽物に差し替える(本物のGoogleは呼ばない)
    @param monkeypatch: pytest.MonkeyPatch 差し替え用
    @param result: dict | Exception 返すクレーム、または投げる例外
    @return None
    """

    def fake_verify(token: str, request: object, audience: str) -> dict[str, Any]:
        """
        偽の検証。audが渡されていることも確認する
        @param token: str ID Token
        @param request: object 通信用オブジェクト(未使用)
        @param audience: str クライアントID
        @return dict: クレーム
        """

        assert audience == CLIENT_ID
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(google_id_token, "verify_oauth2_token", fake_verify)


def test_verify_returns_identity_for_valid_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    正しいトークンならsubと名前を返す
    @param monkeypatch: pytest.MonkeyPatch 差し替え用
    @return None
    """

    patch_verify(monkeypatch, {"sub": "google-123", "name": "Taro"})

    identity = GoogleIdTokenVerifier(CLIENT_ID).verify("token")

    assert identity.sub == "google-123"
    assert identity.name == "Taro"


def test_verify_uses_empty_name_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    名前が無いトークンでも、空の名前で通る
    @param monkeypatch: pytest.MonkeyPatch 差し替え用
    @return None
    """

    patch_verify(monkeypatch, {"sub": "google-123"})

    assert GoogleIdTokenVerifier(CLIENT_ID).verify("token").name == ""


def test_verify_rejects_invalid_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    ライブラリが不正と判断したら401用の例外にする
    @param monkeypatch: pytest.MonkeyPatch 差し替え用
    @return None
    """

    patch_verify(monkeypatch, ValueError("bad token"))

    with pytest.raises(UnauthorizedError):
        GoogleIdTokenVerifier(CLIENT_ID).verify("token")


def test_verify_rejects_token_without_sub(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    subが無いトークンは401
    @param monkeypatch: pytest.MonkeyPatch 差し替え用
    @return None
    """

    patch_verify(monkeypatch, {"name": "Taro"})

    with pytest.raises(UnauthorizedError):
        GoogleIdTokenVerifier(CLIENT_ID).verify("token")
