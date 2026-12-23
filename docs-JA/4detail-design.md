# 詳細設計
`2system-design.md`（構成・API・テーブル）と `3techstack.md`（Flutter / Python / PostgreSQL）を、コードの単位に落とす。
対象は backend。frontend（Flutter）は画面単位で作り、ここでは扱わない（理由: 規則はすべてAPIに集約する方針のため）。
Webフレームワーク・ORMは `3techstack.md` で未決。ここでは FastAPI + SQLAlchemy を仮置きする（暫定。決まったら更新）。

# 1. システムコンテキスト図
```mermaid
flowchart LR
    User["利用者"] --> App["Flutterアプリ"]
    App -->|HTTPS + JWT| System["SNS backend"]
    App -->|ログイン| Google["Google"]
    System -->|ID Token検証| Google
```
- 外部との接点は「利用者」と「Google」のみ（理由: 通知・検索・外部配信は対象外）

# 2. 依存関係図（コンテナ図）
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

# 3. ディレクトリ構成
```
backend/
  app/
    api/            # ルーティング、リクエスト/レスポンスの型、JWT検証
      routers/      # auth, users, posts, photos, follows, reactions, conversations
    services/       # ユースケース（1操作1クラス/関数）
    domain/         # エンティティ、規則、リポジトリ等のインターフェース
    infra/          # DB実装、写真保存、Google検証の実装
    config.py       # 環境変数の読み込みと定数（24時間、ページ上限など）
    main.py         # 起動のみ
  tests/
    unit/           # domain, services
    integration/    # api + DB
  pyproject.toml    # ruff, mypy, pytest の設定
```
- 理由: 層ごとにディレクトリを分け、依存ルール（次節）をimportで検査できるようにする

# 4. 依存ルール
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

# 5. 用意するクラスと関数

## domain
| 名前 | 種類 | 役割 |
|---|---|---|
| User / Post / Photo / Message | エンティティ | `2system-design.md` のテーブルに対応 |
| Follow / Reaction | エンティティ | 同上 |
| DeletionPolicy | クラス | 削除可否の判定（24時間、本人のみ）。投稿とDMで共通 |
| FollowPolicy | クラス | 自己フォローの禁止 |
| UserRepository 等 | インターフェース | 保存・取得。テーブルごとに1つ |
| PhotoStorage | インターフェース | 写真の保存・取得 |
| GoogleTokenVerifier | インターフェース | ID Tokenの検証 |
| DomainError 系 | 例外 | NotFound / Forbidden / Expired / Invalid（APIで404/403/409/422に変換） |

## services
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

## infra
- `Sql*Repository`（各リポジトリの実装）、`VolumePhotoStorage`、`GoogleIdTokenVerifier`、`JwtIssuer`、`TokenHasher`

## 共通の規約
- 引数は3つまで。超える場合は入力用クラスにまとめる（CLAUDE.md）
- 現在時刻は引数 `now` で渡す（理由: 24時間の境界をテストで再現するため。`5how-to-code.md`）
- 数値は `config.py` の定数にする（例: `DELETABLE_HOURS = 24`、`PAGE_LIMIT_MAX = 20`、`ACCESS_TOKEN_MINUTES = 15`、`REFRESH_TOKEN_DAYS = 30`）

# 6. 関数の input / output（型）
`CurrentUserId` は JWT から取り出した `UUID`。`Page[T]` は `items: list[T]` と `next_cursor: datetime | None`。
入力が4つ以上になる場合は `*Input` クラスにまとめる。

## domain（規則）
| 関数 | input | output | 失敗 |
|---|---|---|---|
| DeletionPolicy.ensure_deletable | owner_id: UUID, actor_id: UUID, created_at: datetime（+ now を持つ入力クラス） | None | 他人 → Forbidden、24時間超 → Expired |
| FollowPolicy.ensure_followable | follower_id: UUID, followee_id: UUID | None | 同一 → Invalid |

## services
| メソッド | input | output | 失敗 |
|---|---|---|---|
| AuthService.login_with_google | id_token: str | TokenPair(access, refresh) | 不正・期限切れ → 401 |
| AuthService.refresh_tokens | refresh_token: str | TokenPair | 不正・期限切れ・失効済み → 401 |
| AuthService.logout | refresh_token: str | None | なし（冪等） |
| UserService.get_user | user_id: UUID | User | 404 |
| UserService.update_profile | user_id: UUID, ProfileInput | User | 404 |
| PostService.create_post | author_id: UUID, PostInput(body, photo_id?, parent_id?) | Post | 本文空 422、親/写真なし 404 |
| PostService.delete_post | post_id: UUID, actor_id: UUID, now: datetime | None | 404 / 403 / 409 |
| PostService.list_replies | post_id: UUID, PageQuery | Page[Post] | 親なし 404 |
| PhotoService.upload_photo | owner_id: UUID, PhotoInput(content, content_type) | Photo | 形式・サイズ違反 422 |
| PhotoService.get_photo | photo_id: UUID | Photo + 本体bytes | 404 |
| FollowService.follow | follower_id: UUID, followee_id: UUID | None（冪等） | 相手なし 404、自分 422 |
| FollowService.unfollow | follower_id: UUID, followee_id: UUID | None | なし（冪等） |
| ReactionService.set_reaction | user_id: UUID, post_id: UUID | Reaction | 投稿なし 404 |
| TimelineService.get_timeline | user_id: UUID, PageQuery | Page[TimelinePost] | なし（空の一覧を返す） |
| MessageService.send_message | sender_id: UUID, recipient_id: UUID, body: str | Message | 宛先なし 404、本文空 422 |
| MessageService.list_conversations | user_id: UUID | list[Conversation(相手, 最新メッセージ)] | なし |
| MessageService.list_messages | user_id: UUID, peer_id: UUID, PageQuery | Page[Message] | なし（当事者のみ取得するため他人の分は出ない） |
| MessageService.delete_message | message_id: UUID, actor_id: UUID, now: datetime | None | 404 / 403 / 409 |

- リクエスト/レスポンスの型（JSONの形）、エラーコードの確定、写真の上限は `2system-design.md` の「未定」と同時に決める
- 削除は論理削除（`deleted_at`）。削除済みは404として扱う（`2system-design.md`）

# 7. Scrapy 部分
対象外。
- 理由: 要件（`1requirements.md`）に外部サイトの取得機能がなく、`3techstack.md` にもScrapyは無い。非同期処理もなし
- 将来入れる場合は、`infra` に取得処理を置き、`domain` のインターフェース経由で使う（依存ルールを保つため）

# 8. TDDで進める順番
`5how-to-code.md` の「実装順」に従う。各機能で、規則 → DB操作 → API結合 の順に Red → Green → Refactor を回す。

| 順 | 機能 | 実装する単位（本書の名前） |
|---|---|---|
| 0 | 土台 | `config.py`、DomainError、DB接続とテスト用DBの初期化 |
| 1 | 認証 | GoogleTokenVerifier（偽物で試験）→ JwtIssuer → AuthService |
| 2 | ユーザー | UserRepository → UserService |
| 3 | 投稿 | DeletionPolicy → PostRepository → PostService |
| 4 | 写真 | PhotoStorage → PhotoService |
| 5 | フォロー | FollowPolicy → FollowService |
| 6 | スレッド | PostService の parent_id、list_replies |
| 7 | リアクション | ReactionService |
| 8 | タイムライン | TimelineService |
| 9 | DM | DeletionPolicy を再利用 → MessageService |

- 土台を0番に置く理由: 以降の全機能が使うため
- 認証を最初に置く理由: 他の全APIが要認証のため（`1requirements.md` の優先度1）
- 各機能で依存ルールの検査テストが通ることを確認してから次へ進む
