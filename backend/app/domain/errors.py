class DomainError(Exception):
    """ドメインの例外の親。APIで error.code に変換する"""


class UnauthorizedError(DomainError):
    """未ログイン・トークン不正・期限切れ(401 unauthorized)"""


class NotFoundError(DomainError):
    """対象が存在しない(404 not_found)"""


class ForbiddenError(DomainError):
    """権限がない(403 forbidden)"""


class ExpiredError(DomainError):
    """24時間を過ぎた削除(409 deletion_expired)"""


class InvalidError(DomainError):
    """入力が不正(422 invalid_input)"""
