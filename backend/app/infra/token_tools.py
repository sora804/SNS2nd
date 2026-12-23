import hashlib
import secrets

from app.config import REFRESH_TOKEN_BYTES
from app.domain.interfaces import RefreshTokenGenerator, TokenHasher


class Sha256TokenHasher(TokenHasher):
    """SHA-256でトークンをハッシュ化する(トークンは高エントロピーなのでソルト不要)"""

    def hash(self, raw_token: str) -> str:
        """
        トークンをSHA-256の16進文字列にする
        @param raw_token: str 生のトークン
        @return str: ハッシュ値
        """

        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class SecureRefreshTokenGenerator(RefreshTokenGenerator):
    """暗号論的に安全な乱数でリフレッシュトークンを作る"""

    def generate(self) -> str:
        """
        推測できないトークンを作る
        @param なし
        @return str: URL安全な文字列
        """

        return secrets.token_urlsafe(REFRESH_TOKEN_BYTES)
