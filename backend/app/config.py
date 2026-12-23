import os
from dataclasses import dataclass

# 削除可能時間(時間)
DELETABLE_HOURS = 24
# 一覧1回の取得上限
PAGE_LIMIT_MAX = 20
# アクセストークン(JWT)の有効期間(分)
ACCESS_TOKEN_MINUTES = 15
# リフレッシュトークンの有効期間(日)
REFRESH_TOKEN_DAYS = 30
# 写真サイズの上限(バイト)
PHOTO_MAX_BYTES = 5 * 1024 * 1024
# 投稿本文の最大文字数
POST_BODY_MAX_LENGTH = 500
# DM本文の最大文字数
MESSAGE_MAX_LENGTH = 1000
# 表示名の最大文字数
DISPLAY_NAME_MAX_LENGTH = 50
# 自己紹介の最大文字数
BIO_MAX_LENGTH = 300
# リフレッシュトークンの乱数のバイト数
REFRESH_TOKEN_BYTES = 32
# JWTの署名アルゴリズム
JWT_ALGORITHM = "HS256"

# 必須の環境変数名
ENV_DATABASE_URL = "DATABASE_URL"
ENV_JWT_SECRET = "JWT_SECRET"
ENV_GOOGLE_CLIENT_ID = "GOOGLE_CLIENT_ID"
ENV_PHOTO_DIR = "PHOTO_DIR"


@dataclass(frozen=True)
class Settings:
    """環境変数から読んだ設定値"""

    database_url: str
    jwt_secret: str
    google_client_id: str
    photo_dir: str


def load_settings() -> Settings:
    """
    環境変数から設定を読み込む
    @param なし
    @return Settings: 設定値。未設定の変数があれば KeyError
    """

    # 必須の環境変数を読む(未設定なら例外にして起動を止める)
    return Settings(
        database_url=os.environ[ENV_DATABASE_URL],
        jwt_secret=os.environ[ENV_JWT_SECRET],
        google_client_id=os.environ[ENV_GOOGLE_CLIENT_ID],
        photo_dir=os.environ[ENV_PHOTO_DIR],
    )
