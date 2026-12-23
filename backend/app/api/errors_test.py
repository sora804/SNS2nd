import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.errors import register_error_handlers
from app.domain.errors import (
    DomainError,
    ExpiredError,
    ForbiddenError,
    InvalidError,
    NotFoundError,
    UnauthorizedError,
)


class Payload(BaseModel):
    """入力検証エラーを起こすためのリクエスト"""

    count: int


def build_client(error: Exception) -> TestClient:
    """
    指定の例外を投げるAPIを持つテスト用アプリを作る
    @param error: Exception /fail で投げる例外
    @return TestClient: テスト用クライアント
    """

    app = FastAPI()
    register_error_handlers(app)

    @app.get("/fail")
    def fail() -> None:
        """
        例外を投げる
        @param なし
        @return None
        """

        raise error

    @app.post("/validate")
    def validate(payload: Payload) -> None:
        """
        入力検証だけを行う
        @param payload: Payload リクエスト
        @return None
        """

    return TestClient(app)


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (UnauthorizedError("x"), 401, "unauthorized"),
        (ForbiddenError("x"), 403, "forbidden"),
        (NotFoundError("x"), 404, "not_found"),
        (ExpiredError("x"), 409, "deletion_expired"),
        (InvalidError("x"), 422, "invalid_input"),
    ],
)
def test_domain_error_is_converted_to_common_body(
    error: DomainError, status: int, code: str
) -> None:
    """
    DomainErrorが、決められたステータスと error.code の共通本文になる
    @param error: DomainError 投げる例外
    @param status: int 期待するHTTPステータス
    @param code: str 期待する error.code
    @return None
    """

    response = build_client(error).get("/fail")

    assert response.status_code == status
    assert response.json() == {"error": {"code": code, "message": "x"}}


def test_unknown_domain_error_becomes_500() -> None:
    """
    対応表に無いDomainErrorは500 internal_error になる
    @param なし
    @return None
    """

    response = build_client(DomainError("boom")).get("/fail")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"


def test_validation_error_becomes_422_invalid_input() -> None:
    """
    型の誤りは、FastAPI標準ではなく共通本文の422になる
    @param なし
    @return None
    """

    response = build_client(Exception()).post("/validate", json={"count": "abc"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"
