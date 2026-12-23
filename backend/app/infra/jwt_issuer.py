from datetime import datetime, timedelta
from uuid import UUID

import jwt

from app.config import ACCESS_TOKEN_MINUTES, JWT_ALGORITHM
from app.domain.errors import UnauthorizedError
from app.domain.interfaces import AccessTokenIssuer, AccessTokenVerifier


class JwtIssuer(AccessTokenIssuer, AccessTokenVerifier):
    """署名付き・有効期限ありのJWTを発行・検証する"""

    def __init__(self, secret: str) -> None:
        """
        @param secret: str 署名鍵(.env から渡す)
        @return None
        """

        self._secret = secret

    def issue(self, user_id: UUID, now: datetime) -> str:
        """
        アクセストークンを発行する
        @param user_id: UUID 対象ユーザーのID(subに入れる)
        @param now: datetime 発行時刻(expはここから計算)
        @return str: JWT
        """

        claims = {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        }
        return jwt.encode(claims, self._secret, algorithm=JWT_ALGORITHM)

    def verify(self, token: str, now: datetime) -> UUID:
        """
        JWTを検証してユーザーIDを取り出す
        @param token: str JWT
        @param now: datetime 現在時刻(期限の判定に使う)
        @return UUID: ユーザーID。署名不正・期限切れ・形式不正なら UnauthorizedError
        """

        # 時刻は引数の now で判定したいので、ライブラリ側の exp/iat 検査は切って自前で確認する
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[JWT_ALGORITHM],
                options={"verify_exp": False, "verify_iat": False, "require": ["sub", "exp"]},
            )
            user_id = UUID(claims["sub"])
        except (jwt.InvalidTokenError, ValueError) as error:
            raise UnauthorizedError("JWTが不正") from error

        if claims["exp"] <= now.timestamp():
            raise UnauthorizedError("JWTが期限切れ")
        return user_id
