# 詳細設計
このファイルに書いてあること: 設計を、クラス・関数・型といったコードの単位に落としたもの。先に `2system-design.md` と `3techstack.md` を読むと分かりやすい。

`2system-design.md`（構成・API・テーブル）と `3techstack.md`（Flutter / Python / PostgreSQL）を、コードの単位に落とす。
「共通」「backend（Python）」「frontend（Flutter）」の3部構成。TDDの進め方・順番は `5how-to-code.md`。
技術は `3techstack.md` に従う（backend: FastAPI + SQLAlchemy、frontend: Riverpod・go_router・dio）。
エラーコード・JSONの型・写真の上限は `2system-design.md` の「API設計」で決定済みで、ここではそれに従う。

## 共通

### 1. システムコンテキスト図
```mermaid
flowchart LR
    User["利用者"] --> App["Flutterアプリ"]
    App -->|HTTPS + JWT| System["SNS backend"]
    App -->|ログイン| Google["Google"]
    System -->|ID Token検証| Google
```
- 外部との接点は「利用者」と「Google」のみ（理由: 通知・検索・外部配信は対象外）

### 2. 依存関係図（コンテナ図）
```mermaid
flowchart LR
    App["Flutterアプリ<br/>(コンテナ化しない)"] -->|HTTPS| API
    subgraph backend コンテナ
        API["API (Python)"]
        Vol[("写真ボリューム")]
        API --> Vol
    end
    subgraph db コンテナ
        DB[("PostgreSQL<br/>本番用 / テスト用")]
    end
    API --> DB
```
- コンテナは backend と db の2つ（`2system-design.md` の「コンテナ」に従う）

## backend（Python）

### 1. ディレクトリ構成
```
backend/
  app/
    api/            # ルーティング、リクエスト/レスポンスの型、JWT検証、エラー変換
      routers/      # auth, users, posts, photos, follows, reactions, timeline, conversations
      dependencies.py  # 認証、現在時刻、サービス一式の取得、ページ条件の受け取り
      errors.py     # ドメイン例外 → 共通のエラー本文への変換（1か所）
    services/       # ユースケース（1操作1クラス/関数）
      service_set.py   # 1リクエストで使うサービスの一式
    domain/         # エンティティ、規則、リポジトリ等のインターフェース
      pagination.py    # PageQuery、Page、fetch_page（一覧の共通処理）
    infra/          # DB実装、写真保存、Google検証の実装
    config.py       # 環境変数の読み込みと定数（24時間、ページ上限など）
    service_factory.py  # DBセッションからサービス一式を組み立てる（本番もテストも共通）
    main.py         # 起動のみ（部品を渡してアプリを組み立てる）
    conftest.py     # APIテスト用のクライアント（メモリ上のSQLite、Googleだけ偽物）
  pyproject.toml    # ruff, mypy, pytest の設定
```
- 理由: 層ごとにディレクトリを分け、依存ルール（次節）をimportで検査できるようにする
- テストは `<対象のファイル名>_test.py` として、対象と同じディレクトリに置く（例: `services/auth_service_test.py`。CLAUDE.md）。理由: 対象とテストを並べて探しやすくするため
- 結合テスト（api + DB）も同じ規則で、`api/routers/` の対象ファイルの隣に置く
- テスト用の偽物（Fake）は、使う層のディレクトリの `fakes.py` に置く（例: `services/fakes.py`）。カバレッジの対象外

### 2. 依存ルール
```
api → services → domain ← infra
```
- `domain` は何にも依存しない（フレームワーク・DBを知らない）
- `services` は `domain` のインターフェースだけを使う。`infra` を直接importしない
- `infra` は `domain` のインターフェースを実装する
- `api` が起動時に `infra` の実装を `services` へ渡す（依存性注入）
- 理由: DB・写真保存（Dockerボリューム→S3など）を替えても `domain` と `services` を変えずに済む（`2system-design.md` の「未決」）
- 検査: 層ごとのimportを調べるテストを書く（`2system-design.md` のCI節）
- ログ・エラー処理は専用関数を作らず、発生箇所に直接書く（CLAUDE.md）

### 3. 用意するクラスと関数

#### domain
| 名前 | 種類 | 役割 |
|---|---|---|
| User / Post / Photo / Message | エンティティ | `2system-design.md` のテーブルに対応 |
| Follow / Reaction / RefreshToken | エンティティ | 同上。Reaction に種類は持たない（いいねのみ） |
| PostView / PhotoFile / Conversation | 値 | 画面に返す単位。PostView は投稿＋投稿者＋リアクション数＋閲覧者のリアクション済み |
| PageQuery / Page / fetch_page | 値・関数 | 一覧の共通処理。件数を上限に丸め、1件多く取得して続きの有無を判定し、`next_cursor` を作る |
| PhotoRules | クラス | 写真の形式（JPEG・PNG）とサイズ（5MB）の検証。形式は先頭のバイト列で判定し、形式（Content-Type）を返す |
| DeletionPolicy | クラス | 削除可否の判定（本人のみ→24時間以内の順。ちょうど24時間後までは可）。投稿とDMで共通 |
| FollowPolicy | クラス | 自己フォローの禁止 |
| UserRepository 等 | インターフェース | 保存・取得。テーブルごとに1つ（User / Post / Photo / Follow / Reaction / Message / RefreshToken） |
| PhotoStorage | インターフェース | 写真ファイルの保存・取得 |
| GoogleTokenVerifier | インターフェース | ID Tokenの検証 |
| AccessTokenIssuer / AccessTokenVerifier / TokenHasher / RefreshTokenGenerator | インターフェース | JWTの発行・検証、トークンのハッシュ化、リフレッシュトークンの生成（テストで偽物に替えるため） |
| DomainError 系 | 例外 | NotFound / Forbidden / Expired / Invalid / Unauthorized。APIで 404 `not_found` / 403 `forbidden` / 409 `deletion_expired` / 422 `invalid_input` に変換する（401 `unauthorized` はJWT検証で返す） |

#### services
| クラス | 主なメソッド |
|---|---|
| AuthService | login_with_google, refresh_tokens, logout |
| UserService | get_user, update_profile |
| PostService | create_post, get_post, delete_post, list_replies, list_user_posts |
| PhotoService | upload_photo, get_photo |
| FollowService | follow, unfollow, list_following, list_followers |
| ReactionService | set_reaction, remove_reaction |
| TimelineService | get_timeline |
| MessageService | send_message, list_conversations, list_messages, delete_message |
| PostViewBuilder | build（投稿に投稿者・リアクション数・my_reaction を付ける。投稿・返信・タイムラインで共通） |
| ServiceSet | 上記サービスの一式（1リクエスト＝1DBセッションで組み立てる） |

- 部品が4つ以上のサービスは、`*Dependencies` クラスにまとめて受け取る（`AuthDependencies`、`PostDependencies`）

#### infra
- `Sql*Repository`（各リポジトリの実装）、`VolumePhotoStorage`（`../` による範囲外へのアクセスを拒否）、`GoogleIdTokenVerifier`、`JwtIssuer`（発行と検証）、`Sha256TokenHasher`、`SecureRefreshTokenGenerator`
- `database.py`: ORMモデルと `UtcDateTime`（UTC保存・タイムゾーン付きで読み出し）

#### 共通の規約
- 引数は3つまで。超える場合は入力用クラスにまとめる（CLAUDE.md）
- APIの共通部品（ログイン中のユーザー・サービス・現在時刻）は `ServiceContext[S]` にまとめる（引数を3つ以内にするため）
- 現在時刻は引数 `now` で渡す（理由: 24時間の境界をテストで再現するため。`5how-to-code.md`）
- 数値は `config.py` の定数にする（例: `DELETABLE_HOURS = 24`、`PAGE_LIMIT_MAX = 20`、`ACCESS_TOKEN_MINUTES = 15`、`REFRESH_TOKEN_DAYS = 30`、`PHOTO_MAX_BYTES`（5MB））
- エラーの本文は全APIで `{"error": {"code", "message"}}`。変換は `api` の例外ハンドラ1か所に集約する（共通処理。ログは発生箇所に直接書く）

### 4. 関数の input / output（型）
`CurrentUserId` は JWT から取り出した `UUID`。`Page[T]` は `items: list[T]` と `next_cursor: datetime | None`。
入力が4つ以上になる場合は `*Input` クラスにまとめる。

#### domain（規則）
| 関数 | input | output | 失敗 |
|---|---|---|---|
| DeletionPolicy.ensure_deletable | DeletionTarget(owner_id, created_at), actor_id: UUID, now | None | 他人 → Forbidden、24時間超 → Expired |
| FollowPolicy.ensure_followable | follower_id: UUID, followee_id: UUID | None | 同一 → Invalid |

#### services
`now` は現在時刻（APIが渡す）。`viewer_id` は閲覧している人のID（`my_reaction` の判定に使う）。

| メソッド | input | output | 失敗 |
|---|---|---|---|
| AuthService.login_with_google | id_token: str, now | TokenPair(access, refresh) | 不正・期限切れ → 401 |
| AuthService.refresh_tokens | refresh_token: str, now | TokenPair（古いトークンは失効） | 不正・期限切れ・失効済み → 401 |
| AuthService.logout | refresh_token: str, now | None | なし（冪等） |
| UserService.get_user | user_id: UUID | User | 404 |
| UserService.update_profile | user_id: UUID, ProfileInput(display_name?, bio?, avatar_photo_id?) | User | 404、入力不正 422、他人の写真 403 |
| PostService.create_post | author_id: UUID, PostInput(body, photo_id?, parent_id?), now | PostView | 本文空・長すぎ 422、親/写真なし 404、他人の写真 403 |
| PostService.get_post | post_id: UUID, viewer_id: UUID | PostView | 404 |
| PostService.delete_post | post_id: UUID, actor_id: UUID, now | None | 404 / 403 / 409 |
| PostService.list_replies | post_id: UUID, PageQuery, viewer_id | Page[PostView]（古い順） | 親なし 404 |
| PostService.list_user_posts | user_id: UUID, PageQuery, viewer_id | Page[PostView]（返信を除く、新しい順） | ユーザーなし 404 |
| PhotoService.upload_photo | owner_id: UUID, PhotoInput(content), now | Photo（APIは `photo_id` を返す） | 形式・サイズ違反 422 |
| PhotoService.get_photo | photo_id: UUID | PhotoFile（情報＋本体bytes） | 404 |
| FollowService.follow | follower_id: UUID, followee_id: UUID, now | None（冪等） | 相手なし 404、自分 422 |
| FollowService.unfollow | follower_id: UUID, followee_id: UUID | None | なし（冪等） |
| FollowService.list_following / list_followers | user_id: UUID, PageQuery | Page[User]（フォローした新しい順） | ユーザーなし 404 |
| ReactionService.set_reaction | user_id: UUID, post_id: UUID, now | None（既にあれば何もしない。APIは204） | 投稿なし 404 |
| ReactionService.remove_reaction | user_id: UUID, post_id: UUID | None（APIは204） | なし（冪等） |
| TimelineService.get_timeline | user_id: UUID, PageQuery | Page[PostView] | なし（誰もフォローしていなければ空） |
| MessageService.send_message | sender_id: UUID, MessageInput(recipient_id, body), now | Message | 宛先なし 404、本文空・長すぎ・自分宛 422 |
| MessageService.list_conversations | user_id: UUID | list[Conversation(相手, 最新メッセージ)]（ページ分けなし） | なし |
| MessageService.list_messages | user_id: UUID, peer_id: UUID, PageQuery | Page[Message]（新しい順） | なし（当事者の分だけ取得するため、他人の分は出ない） |
| MessageService.delete_message | message_id: UUID, actor_id: UUID, now | None | 404 / 403 / 409 |

- リクエスト/レスポンスの型（JSONの形）、エラーコード、写真の上限は `2system-design.md` の「API設計」で決定済み。ここのエラー列はそれに従う
- 削除は論理削除（`deleted_at`）。削除済みは404として扱う（`2system-design.md`）


## frontend（Flutter）
画面・遷移・認証・エラー表示の方針は `2system-design.md` の「Flutter（frontend）設計」に従う。ここではコードの単位に落とす。
規則（24時間、権限）はAPIが判定し、アプリは表示と入力だけを担当する。

### 1. 依存ルール
```
presentation → domain ← data
```
- 画面（presentation）は `domain` のリポジトリ（インターフェース）だけを使い、dio を直接呼ばない
- `data` が `domain` を実装し、`app.dart` で組み立てて Riverpod の Provider に渡す
- 検査: 層ごとの import を調べるテストを書く（backend と同じ考え方）

### 2. ディレクトリ構成
```
frontend/lib/
  core/
    api/        # ApiClient（dio）、認証ヘッダ付与、401時の更新（TokenRefresher）
    storage/    # TokenStorage（flutter_secure_storage）
    error/      # AppError、ApiErrorMapper
    config.dart # 接続先URL（--dart-define）、定数
  features/
    auth/ users/ posts/ follows/ messages/
      data/ domain/ presentation/
  app.dart      # ルーティング（go_router）、Providerの組み立て
  main.dart     # 起動のみ
frontend/test/  # lib と同じ構成
```
- 写真・リアクション・スレッド・タイムラインは `posts/` に含める（APIが `/posts` 配下のため）

### 3. 用意するクラス
| 場所 | クラス | 役割 |
|---|---|---|
| core/api | ApiClient | HTTP送信。`Authorization: Bearer` を付ける |
| core/api | TokenRefresher | 401で更新を1回だけ実行し、同時の401は1回にまとめる（更新のたびに古いトークンが無効になるため） |
| core/storage | TokenStorage | JWTとリフレッシュトークンの保存・取得・削除 |
| core/error | AppError / ApiErrorMapper | `error.code` を `unauthorized` 等の種類に変換する。画面は種類で分岐する |
| features/*/domain | User / Post / Message / Conversation / Page&lt;T&gt; | 画面用モデル（JSONの型は `2system-design.md`） |
| features/*/domain | AuthRepository / UserRepository / PostRepository / FollowRepository / MessageRepository | インターフェース |
| features/*/data | Api*Repository | 上の実装。JSON ↔ モデルの変換を持つ |
| features/*/presentation | *Notifier（Riverpod）、*Screen | 状態管理と画面。画面ごとに Notifier を1つ |

- 状態は「読み込み中・成功・失敗」の3つ。一覧は `next_cursor` を持ち、末尾で続きを取得する
- 数値・URLは `config.dart` の定数か `--dart-define`。直書きしない
- 引数は3つまで。超える場合は入力用クラスにまとめる（CLAUDE.md）

### 4. 主な関数の input / output
| 関数 | input | output | 失敗 |
|---|---|---|---|
| AuthRepository.loginWithGoogle | idToken: String | TokenPair | unauthorized |
| AuthRepository.logout | なし | void（トークンを消し、ログイン画面へ） | なし（失敗してもローカルのトークンは消す） |
| UserRepository.getUser | userId: String | User | notFound |
| UserRepository.updateProfile | ProfileInput | User | invalidInput |
| PostRepository.createPost | PostInput(body, photoId?, parentId?) | Post | invalidInput / notFound |
| PostRepository.uploadPhoto | PhotoInput(path) | photoId: String | invalidInput（形式・サイズ違反） |
| PostRepository.deletePost | postId: String | void | forbidden / notFound / deletionExpired |
| PostRepository.getTimeline | PageQuery(cursor?, limit) | Page&lt;Post&gt; | unauthorized |
| PostRepository.setReaction / removeReaction | postId: String | void | notFound |
| FollowRepository.follow / unfollow | userId: String | void | notFound / invalidInput |
| MessageRepository.sendMessage | userId: String, body: String | Message | notFound / invalidInput |
| MessageRepository.listConversations | なし | List&lt;Conversation&gt; | unauthorized |

- 失敗は `AppError` の種類で返し、画面は `2system-design.md` の「エラー表示」の表に従って出し分ける
- 削除ボタンの表示判定は見た目のためだけに `createdAt` を使う。拒否はAPIの409を正とする

### 5. テスト
- 単体: リポジトリ・Notifier・TokenRefresher。ApiClient を偽物に置き換える。成功と失敗の両方を書く
- ウィジェット: 画面の表示・入力・エラー表示（`flutter test`）
- 時刻は引数で渡す（24時間の境界の見た目を再現するため）
- E2Eはしない。実機・エミュレータでの確認は手動
