from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.errors import (
    DomainError,
    ExpiredError,
    ForbiddenError,
    InvalidError,
    NotFoundError,
    UnauthorizedError,
)

# 例外の種類 → (HTTPステータス, error.code)。全APIで共通
ERROR_RESPONSES: dict[type[Exception], tuple[int, str]] = {
    UnauthorizedError: (401, "unauthorized"),
    ForbiddenError: (403, "forbidden"),
    NotFoundError: (404, "not_found"),
    ExpiredError: (409, "deletion_expired"),
    InvalidError: (422, "invalid_input"),
}
# 想定外のDomainErrorに使う応答
FALLBACK_RESPONSE = (500, "internal_error")
# 入力検証エラー(型・必須項目)に使う応答
VALIDATION_STATUS = 422
VALIDATION_CODE = "invalid_input"
# 入力検証エラーでアプリに見せる文言(詳細は返さない)
VALIDATION_MESSAGE = "入力が不正です"


def build_error_body(code: str, message: str) -> dict[str, dict[str, str]]:
    """
    全APIで共通のエラー本文を作る
    @param code: str アプリが分岐に使う error.code
    @param message: str 表示用の文言
    @return dict: {"error": {"code", "message"}}
    """

    return {"error": {"code": code, "message": message}}


async def handle_domain_error(request: Request, error: Exception) -> JSONResponse:
    """
    DomainErrorを共通のエラー本文に変換する
    @param request: Request 受け取ったリクエスト(未使用)
    @param error: Exception 発生した例外
    @return JSONResponse: ステータスと error.code を持つ応答
    """

    status, code = ERROR_RESPONSES.get(type(error), FALLBACK_RESPONSE)
    return JSONResponse(status_code=status, content=build_error_body(code, str(error)))


async def handle_validation_error(request: Request, error: Exception) -> JSONResponse:
    """
    リクエストの型・必須項目の誤りを422の共通本文に変換する
    @param request: Request 受け取ったリクエスト(未使用)
    @param error: Exception 発生した例外
    @return JSONResponse: 422 invalid_input の応答
    """

    return JSONResponse(
        status_code=VALIDATION_STATUS,
        content=build_error_body(VALIDATION_CODE, VALIDATION_MESSAGE),
    )


def register_error_handlers(app: FastAPI) -> None:
    """
    例外ハンドラをアプリに登録する(変換はここ1か所に集約する)
    @param app: FastAPI 登録先
    @return None
    """

    app.add_exception_handler(DomainError, handle_domain_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
