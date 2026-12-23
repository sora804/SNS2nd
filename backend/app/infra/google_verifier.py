from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.domain.entities import GoogleIdentity
from app.domain.errors import UnauthorizedError
from app.domain.interfaces import GoogleTokenVerifier


class GoogleIdTokenVerifier(GoogleTokenVerifier):
    """google-auth を使ってID Tokenを検証する"""

    def __init__(self, client_id: str) -> None:
        """
        @param client_id: str このアプリのGoogle OAuthクライアントID(audの照合に使う)
        @return None
        """

        self._client_id = client_id

    def verify(self, id_token: str) -> GoogleIdentity:
        """
        ID Tokenの署名・期限・audを検証する
        @param id_token: str アプリが受け取ったID Token
        @return GoogleIdentity: 検証結果。不正なら UnauthorizedError
        """

        # 署名・期限・audの検証はライブラリに任せ、失敗は401用の例外にそろえる
        try:
            claims = google_id_token.verify_oauth2_token(
                id_token, google_requests.Request(), self._client_id
            )
        except ValueError as error:
            raise UnauthorizedError("ID Tokenが不正") from error

        # 必須項目(sub)が無いトークンは拒否する
        sub = claims.get("sub")
        if not sub:
            raise UnauthorizedError("ID Tokenにsubが無い")
        return GoogleIdentity(sub=sub, name=claims.get("name") or "")
