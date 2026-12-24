# 言語&フレームワーク
このファイルに書いてあること: 使う言語・フレームワーク・ライブラリと、選んだ理由。

## frontend
Flutter（iOS・Android両対応のアプリ開発フレームワーク）
- 状態管理: Riverpod（理由: 依存の差し替えがテストで簡単）
- ルーティング: go_router（理由: Flutter公式チームが提供）
- HTTPクライアント: dio（理由: 共通処理を差し込める。401時のトークン更新に使う）
- Googleログイン: google_sign_in
- トークン保存: flutter_secure_storage

## backend
Python
FastAPI
- ORM（DB操作をオブジェクトで書くライブラリ）: SQLAlchemy（理由: PostgreSQLで実績が多い）
- テスト: pytest、Ruff（リンター・フォーマッター）、mypy（型チェック）

## DB
PostgreSQL

# 外部APIやライブラリ
- Google認証（ID Token）
- 導入時に最新の対応状況・バージョンを確認する
