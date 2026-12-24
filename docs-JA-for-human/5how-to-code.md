# 開発の仕方
このファイルに書いてあること: 現在の進捗、TDD（テストを先に書く開発）の進め方、実装の順番、テストとコミットのルール。


## 進捗
- 決定: backend を先に最後の機能（DM）まで作り、frontend はそのあとにまとめて作る（理由: 画面がAPIの型に依存するため、APIが固まってから作ると手戻りが少ない）
- backend: 実装順の0〜9（土台、認証、ユーザー、投稿、写真、フォロー、スレッド、リアクション、タイムライン、DM）は実装済み。単体テスト・APIの結合テストが通っている
- frontend: `frontend/` にコードがある（backend の実装とは別に作られたもので、達成状況・テストは未確認。この開発環境にはFlutter SDKが無く、実行できない）
- 未確認・未作成:
  - PostgreSQLでの動作確認（テストはメモリ上のSQLiteで行っている。理由: テストがDBサーバーに依存しないようにするため）
  - `compose.yaml`、Dockerfile、CI（GitHub Actions）
  - `ruff` と `mypy` の設定は `backend/pyproject.toml`。CIでの実行は未設定


## TDDの進め方
1機能ごとに、次のサイクルを回す。

1. Red: 失敗するテストを先に書く。実行して失敗を確認する（理由: テストが本当に検出できるかを確かめる）
2. Green: テストが通る最小のコードを書く
3. Refactor: テストが通ったまま、CLAUDE.md の規約に沿って整える
4. 次のテストへ進む

### 1サイクルの粒度
- 1テスト = 1つの振る舞い。1関数 = 1目的（CLAUDE.md）に合わせる
- 成功ケースと失敗ケースを必ず両方書く（CLAUDE.md）
- 失敗ケースを先に書いてもよい。例: 24時間超過の削除は拒否される

### 使うもの
- backend: pytest、Ruff（リンター・フォーマッター）、mypy（型チェック）
- frontend: `flutter test`、`flutter analyze`（`3techstack.md` がFlutter）
- 実行は `run-alltests` スキル。コミット前に全件通すこと

### テストの種類
| 種類 | 対象 | 使いどころ |
|---|---|---|
| 単体 | 関数・クラス1つ | 全コードに必須（`1requirements.md` の品質） |
| 結合 | API+DB | エンドポイントごとに、成功・認可エラー・存在しないIDの3種類。`api/routers/*_test.py` に置く（メモリ上のSQLite、Googleだけ偽物） |
| E2E | 画面からの一連操作 | 対象外（暫定。ポートフォリオで範囲を絞るため） |

## 実装順
`1requirements.md` の優先度に合わせる。前の層が他の前提になるため、順番は変えない。

| 順 | 機能 | 先に書くテスト（Red） |
|---|---|---|
| 1 | 認証 | 正しいGoogle ID Tokenで、JWTが発行される / 不正・期限切れトークンは401 |
| 2 | ユーザー | 自分の情報を取得できる / 存在しないIDは404 / 他人のプロフィールは更新できない |
| 3 | 投稿 | 本文のみで作成できる / 本文が空は拒否 / 24時間以内は本人が削除できる / 24時間超・他人の投稿は削除不可 |
| 4 | 写真 | 画像をアップロードして投稿に添付できる / 形式・サイズ違反は拒否 |
| 5 | フォロー | フォローできる / 二重フォローは冪等 / 自分自身は拒否 / 解除できる |
| 6 | スレッド | `parent_id` 指定で返信できる / 存在しない親は404 / 返信一覧が取れる |
| 7 | リアクション | 付けられる / 同じ投稿に2回付けても1つのまま（冪等）/ 外せる |
| 8 | タイムライン | フォロー中の投稿のみ / 返信は出ない / カーソルで続きが取れる |
| 9 | DM | 送信できる / 会話一覧が取れる / 当事者以外は閲覧不可 / 24時間超は削除不可 |

### 各機能で書く順番
1. ドメインの規則（24時間判定、自己フォロー禁止など）の単体テスト → 実装
2. DB操作の単体テスト → 実装
3. APIの結合テスト → エンドポイント実装
4. frontend の画面（`flutter test`）

理由: 規則を最初に固定すると、API・画面の実装がその規則に依存でき、下の層から壊れにくくなる。

## 実装する単位
名前は `4detail-design.md` のクラス名。各機能で Red → Green → Refactor を回す。

### backend
| 順 | 機能 | 実装する単位 |
|---|---|---|
| 0 | 土台 | `config.py`、DomainError、DB接続とテスト用DBの初期化 |
| 1 | 認証 | GoogleTokenVerifier（偽物で試験）→ JwtIssuer → AuthService |
| 2 | ユーザー | UserRepository → UserService |
| 3 | 投稿 | DeletionPolicy → PostRepository → PostService |
| 4 | 写真 | PhotoRules → PhotoStorage → PhotoService |
| 5 | フォロー | FollowPolicy → FollowService |
| 6 | スレッド | PostService の parent_id、list_replies |
| 7 | リアクション | ReactionService |
| 8 | タイムライン | TimelineService |
| 9 | DM | DeletionPolicy を再利用 → MessageService |

- 土台を0番に置く理由: 以降の全機能が使うため
- 認証を最初に置く理由: 他の全APIが要認証のため（`1requirements.md` の優先度1）
- 各機能で依存ルールの検査テストが通ることを確認してから次へ進む

### frontend
backend の該当APIが結合テストを通ってから作る（理由: 画面はAPIの型に依存するため）。

| 順 | 機能 | 実装する単位 |
|---|---|---|
| 0 | 土台 | config、AppError、ApiClient、TokenStorage、TokenRefresher |
| 1 | 認証 | AuthRepository → ログイン画面（401時のログイン画面への遷移を含む） |
| 2 | ユーザー | UserRepository → プロフィール・設定画面 |
| 3 | 投稿・写真 | PostRepository → 投稿作成画面 |
| 4 | フォロー | FollowRepository → フォロー・フォロワー一覧 |
| 5 | スレッド・リアクション・タイムライン | 投稿詳細、タイムライン画面（カーソルで続きを取得） |
| 6 | DM | MessageRepository → DM一覧・会話画面 |

- 各機能で、リポジトリ（偽物のApiClientで単体テスト）→ Notifier → 画面 の順に進める

## テストを書くときの規約
- テストファイルは `<対象のファイル名>_test.py` とし、対象と同じディレクトリに置く（CLAUDE.md）
- テスト名は期待する振る舞いで付ける。例: `test_delete_post_rejects_after_24_hours`
- 名前に日本語は使わない。コメントは日本語（CLAUDE.md）
- 24時間などの数値は定数にする。テストでも同じ定数を使う（理由: 値の変更に追従する）
- 時刻は現在時刻に依存させず、引数で渡す（理由: 24時間の境界をテストで再現できる）
- 外部サービス（Google認証）はテストでは偽物に置き換える。本物は呼ばない
- テストごとにDBを初期状態に戻す（理由: テスト同士の影響を避ける）

## コミット前のチェック
- `ruff check` / `ruff format --check` が通る
- `mypy` が通る
- 全テストが通る
- 新規・変更のコードにテストがある
- 秘密情報が含まれていない（`2system-design.md` の「githubに上げるの禁止のもの」）

## 決定
- E2E: 入れない（上の「テストの種類」）
- リアクションを2回付けたとき: 何もしない（冪等。`2system-design.md`）
- カバレッジ: backend は80%、frontend は実測してから決める（`2system-design.md` のCI節）
