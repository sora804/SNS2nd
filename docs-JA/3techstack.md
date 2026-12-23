# 言語&フレームワーク

## frontend
flutter
- 状態管理: Riverpod（理由: 依存の差し替えがテストで簡単）
- ルーティング: go_router（理由: Flutter公式チームが提供）
- HTTPクライアント: dio（理由: 共通処理を差し込める。401時のトークン更新に使う）
- Googleログイン: google_sign_in
- トークン保存: flutter_secure_storage

## backend
python
fastapi
- ORM: SQLAlchemy（理由: PostgreSQLで実績が多い）
- テスト: pytest、Ruff、mypy

## DB
PostgreSQL

# 外部APIやライブラリらへん
- Google認証（ID Token）
- 導入時に最新の対応状況・バージョンを確認する
