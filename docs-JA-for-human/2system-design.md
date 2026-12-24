このファイルに書いてあること: 作る対象（ドメイン）と範囲、全体構成とデータの流れ、テーブル、Docker、CI、API、Flutter設計、環境変数。

用語
- 冪等: 同じ操作を何回行っても、結果が1回行ったときと同じになること
- JWT: ログイン後にAPIへ送る、署名付きの通行証（アクセストークン）
- ID Token: Googleがログイン成功時にアプリへ渡す証明書
- カーソル式ページネーション: 「ここより古いもの」と位置を指定して、一覧を続きから取る方式
- 論理削除: 行を消さず、`deleted_at` に日時を入れて「削除済み」と扱うこと

# ドメインは何か
- ユーザー: Google認証でログイン、プロフィール、設定。閲覧はログイン済みのみ
- 投稿: 本文と写真(任意)のセット。投稿から24時間以内のみ削除可
- スレッド: 他ユーザーの投稿に対する投稿(投稿の親子関係)
- フォロー: ユーザー間の関係(フォローする側・される側)
- リアクション: 投稿に対する反応
- メッセージ(DM): ユーザー間。送信から24時間以内のみ削除可。承認制はなし
- 通知: 対象外
- 安全(ブロック・通報): 対象外

## スコープ
- 対象: ユーザー、投稿、スレッド、フォロー、リアクション、メッセージ
- 対象外(今回): 通知、ブロック・通報、検索ページ
- 理由: ポートフォリオ目的のため範囲を絞る

## ドメインとページの対応
- プロフィール: ユーザー、フォロー
- 設定: ユーザー
- タイムライン: 投稿、スレッド、リアクション、フォロー
- DM画面: メッセージ

## データの流れ
- 下の「全体構成図とデータの流れ」で記述する

ページ
プロフィール
設定
タイムライン

検索ページは今はなしで


# 全体構成図とデータの流れ

## 全体構成
```mermaid
flowchart LR
    App["Flutterアプリ (iOS/Android)"] -->|HTTPS + JWT| API["backend API (Python)"]
    App -->|Googleログイン| Google["Google"]
    API -->|ID Token検証| Google
    API --> DB[("PostgreSQL")]
    API --> Storage["Dockerボリューム (写真ファイル)"]
```
- アプリはDBに直接つながず、必ずAPIを通す（理由: 認可と24時間などの規則をAPIに集約する）
- 非同期処理はなし（下の「非同期処理」）。リクエストの中で完結する

## データの流れ
権限と規則の判定はすべてAPIで行い、アプリは表示と入力だけを担当する（理由: アプリ側の判定は改ざんされうる）。

### ログイン
```mermaid
sequenceDiagram
    participant A as アプリ
    participant G as Google
    participant S as API
    participant D as DB
    A->>G: Googleでログイン
    G-->>A: ID Token
    A->>S: POST /auth/google (ID Token)
    S->>G: ID Tokenを検証
    S->>D: google_sub でユーザーを検索、なければ作成
    S-->>A: JWT + リフレッシュトークン
    Note over A,S: 以降は Authorization: Bearer JWT
    A->>S: POST /auth/refresh (リフレッシュトークン)
    S-->>A: 新しいJWT + 新しいリフレッシュトークン
```
- 失敗: ID Tokenが不正・期限切れなら401（JWTは発行しない）
- 失敗: リフレッシュトークンが不正・期限切れ・失効済みなら401（再ログインさせる）

### 投稿（写真つき）
```mermaid
sequenceDiagram
    participant A as アプリ
    participant S as API
    participant D as DB
    A->>S: POST /photos (画像)
    S->>D: photos に登録
    S-->>A: photo_id
    A->>S: POST /posts (本文, photo_id, parent_id任意)
    S->>D: posts に登録
    S-->>A: 作成した投稿
```
- 写真なしなら最初の2行は省く。返信は `parent_id` を付けるだけで同じ流れ
- 失敗: 本文が空・親投稿が存在しない・写真の形式やサイズ違反は拒否

### 読み取り（Get）
APIでGETが来たら、次の順に処理する。エラーはlogに書き、APIにはエラーと伝える。

#### タイムライン `GET /timeline`
JWTを検証し、ユーザーIDを取り出す
↓
followsから、自分がフォローしているユーザーのIDを取得
↓
postsから、そのユーザーの投稿を新しい順に20件取得（`parent_id IS NULL`、`deleted_at IS NULL`）
カーソル（最後の投稿の `created_at`）があれば、それより古いものから
↓
author（users）と写真、リアクション数をまとめる
↓
投稿の一覧と、次のカーソルをアプリに返す

#### 返信一覧 `GET /posts/{id}/replies`
親投稿が存在するか確認（なければ404）
↓
postsから `parent_id = {id}` の投稿を古い順に取得
↓
一覧と次のカーソルを返す

#### 会話一覧 `GET /conversations`
messagesから、自分が送信者か受信者のものを取得
↓
相手ごとにまとめ、最新の1件だけを残す
↓
相手のユーザー情報と最新メッセージを返す

### 書き込み（Post・Put・Delete）
権限と規則の判定は、すべてAPI側で行う。違反なら、DBに書かずにエラーを返す。

#### 投稿の削除 `DELETE /posts/{id}`
投稿が存在するか確認（なければ404）
↓
投稿者が本人か確認（違えば403）
↓
`created_at` から24時間以内か確認（超過なら409。24時間は定数）
↓
`deleted_at` に現在時刻を記録して終了

#### フォロー `PUT /users/{id}/follow`
相手が存在するか確認（なければ404）
↓
自分自身でないか確認（自分なら拒否）
↓
followsに登録。既にあれば何もしない（冪等）

#### リアクション `PUT /posts/{id}/reaction`
投稿が存在するか確認（なければ404）
↓
reactionsに登録。同じ `(user_id, post_id)` が既にあれば何もしない（決定。理由: 種類が1つだけなので上書きしても結果が同じで、`PUT` の冪等性に合う）

#### DM送信 `POST /conversations/{id}/messages`
宛先ユーザーが存在するか確認（なければ404）
↓
本文が空でないか確認
↓
messagesに登録して、作成したメッセージを返す

#### DMの削除 `DELETE /messages/{id}`
メッセージが存在するか確認
↓
送信者が本人か確認
↓
`created_at` から24時間以内か確認
↓
`deleted_at` に現在時刻を記録して終了

### 共通のエラーの流れ
- JWTなし・不正・期限切れ: 401（`POST /auth/google` と `POST /auth/refresh` 以外すべて）
- 権限なし（他人の投稿の削除など）: 403
- 対象が存在しない（削除済みを含む）: 404
- 24時間超過の削除: 409（決定。「API設計」の「エラーコード」参照）
- 入力の不正（本文が空、写真の形式違反など）: 422

### 写真の保存と配信
- 写真の保存先: Dockerボリューム（決定）。DBにはパスだけ入れる。保存・取得は `infra` の1ファイルに閉じ込める（理由: あとでMinIOやS3に替えても `domain` を変えずに済む）
- 写真の配信: APIが `GET /photos/{id}` で返す（理由: 認可をAPIに集約する。ログイン済みのみ閲覧可）
- 制約: ボリュームはDBと別にバックアップが必要。サーバーを複数にすると共有できない（ポートフォリオでは許容）

### 決定: JWTのリフレッシュを入れる
- アクセストークン（JWT）は短命（15分・暫定）、リフレッシュトークンは長命（30日・暫定）
- 理由: JWTが盗まれても被害期間を短くでき、リフレッシュトークンはサーバー側で無効化できる（ログアウト時に失効）
- リフレッシュトークンはDBにハッシュで保存する（理由: DBが漏れても、そのまま使われないため）
- 更新のたびにリフレッシュトークンも新しく発行し、古いものは無効にする（理由: 盗まれたトークンの再利用を防ぐ）
- テーブル（`refresh_tokens`）は「テーブル」節で設計する

## テーブル
最初のメモ（ノートに書いて考えた内容）
- 投稿テーブルが要る。投稿に対する投稿をどう表すか
- 全ユーザーのid・ユーザー名を持つテーブルが要る
- フォローは、主のidとフォロワーidで表す

### テーブル設計（暫定）
上のメモへの答え: 投稿への投稿は `posts.parent_id`（自己参照）で表す。理由: スレッドも投稿と同じ形で、テーブルを増やさずに済む。

#### users
| カラム | 型 | 制約・備考 |
|---|---|---|
| id | UUID | PK |
| google_sub | 文字列 | UNIQUE、NOT NULL。Googleの不変ID（理由: メールは変わりうる） |
| display_name | 文字列 | NOT NULL |
| bio | 文字列 | NULL可 |
| avatar_photo_id | UUID | FK photos.id、NULL可 |
| created_at | 日時 | NOT NULL |

#### photos
| カラム | 型 | 制約・備考 |
|---|---|---|
| id | UUID | PK |
| owner_id | UUID | FK users.id、NOT NULL |
| storage_path | 文字列 | NOT NULL。ボリューム内の相対パス（理由: 絶対パスだと環境が変わると壊れる） |
| content_type | 文字列 | NOT NULL。配信時のContent-Typeに使う |
| created_at | 日時 | NOT NULL |

#### posts
| カラム | 型 | 制約・備考 |
|---|---|---|
| id | UUID | PK |
| author_id | UUID | FK users.id、NOT NULL |
| body | 文字列 | NOT NULL |
| photo_id | UUID | FK photos.id、NULL可（写真は任意、1枚） |
| parent_id | UUID | FK posts.id、NULL可。NULLなら通常の投稿、値ありなら返信 |
| created_at | 日時 | NOT NULL。24時間の削除可否の起点 |
| deleted_at | 日時 | NULL可。論理削除（理由: 返信の親子関係を壊さない） |

- タイムラインは `parent_id IS NULL` のみ表示（暫定。返信は投稿の詳細で見る）
- 索引: `(author_id, created_at DESC)`（ユーザーの投稿一覧）、`(parent_id, created_at)`（返信一覧）

#### follows
| カラム | 型 | 制約・備考 |
|---|---|---|
| follower_id | UUID | FK users.id（フォローする側） |
| followee_id | UUID | FK users.id（される側） |
| created_at | 日時 | NOT NULL |

- PK: `(follower_id, followee_id)`（理由: 二重フォローを防ぐ。`PUT` の冪等性とも合う）
- CHECK: `follower_id <> followee_id`（自分自身はフォロー不可）
- 索引: `followee_id`（フォロワー一覧）

#### reactions
| カラム | 型 | 制約・備考 |
|---|---|---|
| user_id | UUID | FK users.id |
| post_id | UUID | FK posts.id |
| created_at | 日時 | NOT NULL |

- PK: `(user_id, post_id)`（理由: 1人1投稿に1つ）
- 種類（kind）の列は持たない。リアクションは「いいね」のみ（決定。理由: 要件は「付ける、外す」だけで、種類の指定がない。必要になったら列を足す）

#### messages
| カラム | 型 | 制約・備考 |
|---|---|---|
| id | UUID | PK |
| sender_id | UUID | FK users.id、NOT NULL |
| recipient_id | UUID | FK users.id、NOT NULL |
| body | 文字列 | NOT NULL |
| created_at | 日時 | NOT NULL。24時間の削除可否の起点 |
| deleted_at | 日時 | NULL可。論理削除 |

- 会話テーブルは作らない。会話は `(sender_id, recipient_id)` の組から導く（理由: 1対1のみで、承認制もなく状態を持たない）
- 索引: `(sender_id, recipient_id, created_at)`

#### refresh_tokens
| カラム | 型 | 制約・備考 |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK users.id、NOT NULL |
| token_hash | 文字列 | UNIQUE、NOT NULL。SHA-256のハッシュ。生の値は保存しない（理由: DBが漏れても、そのまま使われないため） |
| expires_at | 日時 | NOT NULL。発行から30日（`REFRESH_TOKEN_DAYS`） |
| revoked_at | 日時 | NULL可。更新・ログアウトで日時を入れる（理由: 使用済みトークンの再利用を401にするため） |

- 更新のたびに新しい行を作り、使った行に `revoked_at` を入れる
- 失効済みの再利用を検出したときに、そのユーザーの全トークンを失効させる処理は入れない（理由: ポートフォリオで範囲を絞る）

#### 関係
- users 1 — N posts / photos / messages（送信・受信）
- users N — N users（follows）
- users N — N posts（reactions）
- posts 1 — N posts（parent_id）
- users 1 — N refresh_tokens

#### 決定
- ユーザー設定: 別テーブルは作らず、必要になった項目を users に列として足す。今は `display_name`・`bio`・`avatar_photo_id` のみ（理由: 要件に具体的な設定項目がなく、項目が少ないうちは別テーブルが過剰）
- DB製品: PostgreSQL（`3techstack.md`）
- `users` と `photos` は互いに参照する（`users.avatar_photo_id` → `photos.id`、`photos.owner_id` → `users.id`）。`avatar_photo_id` のFKは、テーブル作成後に付ける（`use_alter`。理由: 循環参照のため）
- 日時はUTCで保存し、読み出し時も必ずタイムゾーン付きにする。タイムゾーン無しの値は保存を拒否する（理由: 24時間の判定がずれるのを防ぐ）


## 非同期処理
なし（予定）

## ログイン、認証認可のフロー
未記入。ログインの流れは「データの流れ」の「ログイン」、トークンの方針は「決定: JWTのリフレッシュを入れる」を見る。

## Dockerとコンテナ
- 写真用のボリュームを backend に付ける（`compose` の `volumes`）。マウント先は定数・環境変数にし、直書きしない

### 用意するファイル
Dockerfile（backend、db）
compose.yaml
.dockerignore

### コンテナ
コンテナは python（backend）、postgreSQL（db）の2つ。起動を一本化するため。

| コンテナ | 中身 | volume | 備考 |
|---|---|---|---|
| db | PostgreSQL | データ用 | 初期化SQLでテスト用DBも作る |
| backend | Python（API） | 写真用 | `db` が起動してから動かす |

- frontend（Flutter）はコンテナにしない。理由: iOS・Androidのアプリで、端末やエミュレータ上で動く。要件にWebは無く、コンテナで動かす意味が薄い
- アプリは、起動した backend のAPIにHTTPSでつなぐ

### テスト用DB
- 本番用とは別のDBを作る（例: `sns_test`）。理由: テストが本番のデータを壊さないため
- DB名・ユーザー・パスワードは `.env` に書く（直書き禁止、`.gitignore` で除外）

### 決定
- 開発時の接続: 接続先URLを `--dart-define` で渡す。Androidエミュレータは `http://10.0.2.2:<port>`、iOSシミュレータは `http://localhost:<port>`（理由: Androidエミュレータでは `localhost` が端末自身を指し、`10.0.2.2` がPCを指すため）。実機はPCのIPアドレス
- HTTPS化: ローカル開発はHTTPでよい。HTTPSは本番用で、ポートフォリオでは本番運用しないため対象外（理由: 非機能要件の「可用性」と同じ。通信はHTTPSのみ、とした要件は、公開する場合の条件として残す）
- 注意: iOS・Androidとも、HTTP通信は標準で制限される。開発ビルドだけ許可する設定が要る（導入時に最新の手順を確認する）

## CI
CI（継続的インテグレーション）: コードをpushするたびに、テストなどを自動で実行する仕組み。

### 自動チェックの種類
自動テスト
| 種類 | 何をするか | 例 |
|---|---|---|
| 静的解析 | 動かさずに、書き間違いを探す | つづりを間違えた変数がある |
| 単体テスト | 部品1つを確かめる | 税の計算が合っている |
| 結合テスト | 部品をつないで確かめる | 計算した金額が注文データに保存される |
| E2Eテスト | 利用者と同じように最初から最後まで操作する | 商品を選んで購入を完了できる |

コードを検査するツール
| 種類 | 何を見つけるか | 例 |
|---|---|---|
| リンター | 使っていない変数、バグになりやすい書き方 | ESLint(JavaScript)、Ruff(Python) |
| 型チェック | 数値の場所に文字列を渡す、などの誤り | TypeScript(tsc)、mypy(Python) |
| フォーマッター | 字下げや改行などの見た目の乱れ | Prettier、ruff format |
| セキュリティ解析 | 脆弱性になりうる書き方 | CodeQL、Semgrep |

CLAUDE.md（このプロジェクトのコーディング規約）を元にしたチェックも検討する。

### 自動テストの設計（暫定）
GitHub Actions で実行する。`3techstack.md` の構成（backend: Python+PostgreSQL、frontend: Flutter）が前提。

#### 実行タイミング
- `develop` と `main` への push、およびそれらへのPR
- 理由: `main` へ直接pushしない運用（CLAUDE.md）なので、マージ前にPRで検出する

#### jobの分け方
「buildと自動テストはjobを分ける」という方針に従う。理由: 失敗の原因（ビルドか、テストか）がすぐ分かる。

| job | 内容 | 失敗の意味 |
|---|---|---|
| build | `docker compose build`（db・backend） | コンテナが作れない |
| backend-lint | `ruff check`、`ruff format --check`、`mypy` | 書き方・型の誤り |
| backend-test | `pytest`（PostgreSQLのサービスコンテナを使う） | 振る舞いの誤り |
| frontend-lint | `flutter analyze`、`dart format --set-exit-if-changed` | 書き方の誤り |
| frontend-test | `flutter test` | 振る舞いの誤り |
| security | CodeQL（対象はbackendのPythonのみ） | 脆弱性になりうる書き方 |

- lint と test は別jobにして並列で動かす（理由: 待ち時間を短くし、失敗の種類を分ける）
- 全jobが通らないとマージ不可にする（ブランチ保護）

#### テストの種類ごとの扱い
| 種類 | CIで実行 | 備考 |
|---|---|---|
| 静的解析 | する | lint jobで実行 |
| 単体テスト | する | 外部サービスは偽物に置き換えるので、ネットワーク不要 |
| 結合テスト | する | backend-test でDBに接続する。テストごとにDBを初期状態に戻す |
| E2E | しない（暫定） | ポートフォリオで範囲を絞る。`5how-to-code.md` と揃える |

#### 秘密情報
- テスト用の値のみを使う。本物のGoogleシークレット、署名鍵は使わない
- CIに必要な値は GitHub Secrets に置く。ワークフローに直書きしない（CLAUDE.md の禁止事項）

#### CLAUDE.md を元にしたチェック（上の「CLAUDE.mdを元にしたチェックも検討」への答え）
結論: ツールの設定で表せる規約だけ自動化する。設計の良し悪しは自動化せず、レビューで見る。
理由: 「1関数1目的」「God class禁止」は機械で判定できず、無理に作ると誤検出が増えるため。

| 規約 | 自動化 | 方法（候補。導入時に動作を確認する） |
|---|---|---|
| 引数4つ以上の関数は禁止 | する | Ruff `PLR0913`、`lint.pylint.max-args = 3` |
| 数値は定数に | する | Ruff `PLR2004`（マジックナンバー） |
| 関数にコメント（docstring） | する | Ruff `D103` など（有無のみ。中身の形式は見ない） |
| 依存ルール（`api` → `services` → `domain` ← `infra`） | する | importを調べるテストを書く（`4detail-design.md` の依存ルールと同時に決める） |
| ネストしたif・複雑なmatchの禁止 | 一部 | Ruff `SIM102` など。見逃しは許容 |
| 関数・変数名に日本語を使わない | しない | レビュー。日本語名はコードに出ればすぐ分かる |
| 1関数1目的、1クラス1目的 | しない | レビュー |
| ログ・エラー処理を専用関数にしない | しない | レビュー |
| 新規コードにテストがある | 一部 | カバレッジの下限で間接的に検出（下記） |

- 設定は `backend/pyproject.toml` に書き、backend-lint で実行する
- Flutter側は、まず `flutter analyze` の標準ルールのみ。規約専用のルールは入れない（理由: 設定の手間が大きく、ポートフォリオの範囲を超える）

#### カバレッジの下限
- backend: 80%（暫定）。`pytest --cov --cov-fail-under=80` を backend-test で実行する
- 理由: 全コードにテストを書く方針（`1requirements.md` の品質）なので、下限を置いて書き忘れを検出する。100%にしない理由は、起動用コードなど、テストの価値が低い部分があるため
- frontend: 下限なし。理由: `flutter test --coverage` に、下限で失敗させる標準機能が無いため。実測してから決める
- 実際の値を見て、無理がなければ引き上げる

#### 決定: セキュリティ検査は CodeQL
- 理由: GitHub Actions の公式対応で導入が簡単。ポートフォリオで範囲を絞る方針（Semgrepはルール選定が要るため見送り）
- 対象はbackend（Python）のみ。frontend（Dart）は対象外（理由: CodeQLの対応言語に含まれない想定。導入時に最新の対応状況を確認する）




## テスト設計、戦略（未決定）
テスト全体の戦略は未記入。今ある方針は、「CI」の「テストの種類ごとの扱い」と `5how-to-code.md` を見る。

# API設計
作るAPIは、投稿API、タイムラインを見るAPI、ユーザーを見るAPIなど。一覧は「エンドポイント」を見る。

## 前提（暫定）
- 認証: Google ID Token を検証し、自前のJWTを発行。以降は `Authorization: Bearer` で認証（理由: モバイル(iOS/Android)でCookie運用を避ける）
- 閲覧はログイン済みのみ（要件）。そのため `POST /auth/google` と `POST /auth/refresh` 以外は全て要認証
- 一覧はカーソル式ページネーション `?cursor=&limit=`（理由: 投稿追加でずれない）
- DMの承認制はなし（暫定。承認制にする場合は申請・承認APIを追加）
- パスの接頭辞は `/api/v1`

## エンドポイント

### 認証
| メソッド | パス | 内容 |
|---|---|---|
| POST | /auth/google | Google ID Tokenを検証しJWTとリフレッシュトークンを発行 |
| POST | /auth/refresh | リフレッシュトークンを検証し、新しいJWTとリフレッシュトークンを発行 |
| POST | /auth/logout | ログアウト（リフレッシュトークンを失効） |

### ユーザー
| メソッド | パス | 内容 |
|---|---|---|
| GET | /users/me | 自分の情報 |
| PATCH | /users/me | プロフィール・設定の更新 |
| GET | /users/{user_id} | ユーザー表示 |

### 投稿・スレッド
| メソッド | パス | 内容 |
|---|---|---|
| POST | /posts | 投稿作成（本文+写真任意。`parent_id` 指定で返信=スレッド） |
| GET | /posts/{post_id} | 投稿の単体取得 |
| DELETE | /posts/{post_id} | 投稿削除（本人のみ、投稿から24時間以内） |
| GET | /posts/{post_id}/replies | 返信一覧 |
| GET | /users/{user_id}/posts | ユーザーの投稿一覧 |
| GET | /timeline | タイムライン（フォロー中ユーザーの投稿） |

### 写真
| メソッド | パス | 内容 |
|---|---|---|
| POST | /photos | 写真アップロード。返ったIDを投稿作成で指定（理由: 本文と画像の送信を分離） |
| GET | /photos/{photo_id} | 写真の取得（要認証。理由: 保存先がボリュームなので、APIが返す） |

### フォロー
| メソッド | パス | 内容 |
|---|---|---|
| PUT | /users/{user_id}/follow | フォローする（冪等） |
| DELETE | /users/{user_id}/follow | フォロー解除 |
| GET | /users/{user_id}/following | フォロー中一覧 |
| GET | /users/{user_id}/followers | フォロワー一覧 |

### リアクション
| メソッド | パス | 内容 |
|---|---|---|
| PUT | /posts/{post_id}/reaction | リアクションを付ける（冪等。1人1投稿1つ） |
| DELETE | /posts/{post_id}/reaction | リアクションを外す |

### メッセージ(DM)
| メソッド | パス | 内容 |
|---|---|---|
| GET | /conversations | 会話一覧（DM画面） |
| GET | /conversations/{user_id}/messages | 相手との履歴 |
| POST | /conversations/{user_id}/messages | 送信 |
| DELETE | /messages/{message_id} | 削除（送信者のみ、送信から24時間以内） |

## エラーコード（決定）
| ステータス | 意味 | `error.code` |
|---|---|---|
| 401 | 未ログイン・トークン不正・期限切れ | `unauthorized` |
| 403 | 権限なし（他人の投稿・DMの削除など） | `forbidden` |
| 404 | 存在しない（削除済みを含む） | `not_found` |
| 409 | 24時間を過ぎた削除 | `deletion_expired` |
| 422 | 入力の不正（本文が空、自分をフォロー、写真の形式・サイズ違反） | `invalid_input` |

- 24時間超過は409にする。理由: リクエストの書き方は正しく、投稿の状態（経過時間）のせいで拒否されるため。422は入力そのものの誤りに限る
- エラー本文は全APIで共通: `{"error": {"code": "...", "message": "..."}}`。理由: アプリが `code` で分岐でき、`message` は表示用に分けられる
- `domain` の例外（NotFound / Forbidden / Expired / Invalid）と1対1で対応する（`4detail-design.md`）

## リクエスト/レスポンスの型（決定）
共通: IDはUUID文字列、日時はUTCのISO 8601文字列（理由: 端末のタイムゾーンに依存させない）。項目名は snake_case。`?` は省略可。

| 名前 | 項目 |
|---|---|
| TokenPair | `access_token`, `refresh_token` |
| User | `id`, `display_name`, `bio?`, `avatar_photo_id?`, `created_at` |
| Post | `id`, `author: User`, `body`, `photo_id?`, `parent_id?`, `reaction_count`, `my_reaction: bool`, `created_at` |
| Message | `id`, `sender_id`, `recipient_id`, `body`, `created_at` |
| Conversation | `peer: User`, `last_message: Message` |
| Page\<T\> | `items: T[]`, `next_cursor?`（`null`なら最後） |

| API | リクエスト | レスポンス |
|---|---|---|
| POST /auth/google | `id_token` | TokenPair |
| POST /auth/refresh | `refresh_token` | TokenPair |
| POST /auth/logout | `refresh_token` | 204 |
| PATCH /users/me | `display_name?`, `bio?`, `avatar_photo_id?` | User |
| POST /photos | multipart の `file` | `photo_id` |
| POST /posts | `body`, `photo_id?`, `parent_id?` | Post |
| PUT /posts/{id}/reaction | なし | 204 |
| POST /conversations/{user_id}/messages | `body` | Message |
| GET（一覧） | `?cursor=&limit=` | Page\<…\> |
| DELETE・PUT（フォロー） | なし | 204 |

- 削除済みの投稿・メッセージは返さない（404）
- `my_reaction` を含める理由: アプリがタイムライン表示だけでリアクション済みか判定でき、追加のAPI呼び出しが要らない
- `limit` の上限は20（定数。「性能」の要件）。超えた値は20として扱う

## 写真の上限（暫定）
- 形式: JPEG、PNG（理由: 端末のカメラ・ギャラリーで一般的で、検証が簡単）
- サイズ: 5MBまで。定数にする（`config.py`）。超過は422
- 検証は拡張子ではなく中身（先頭のバイト列）で行う（理由: 拡張子は偽装できる）
- 1投稿に1枚（テーブル設計に合わせる）

## 実装で決めたこと（API）
実装（backend 0〜9）で決めた内容。上の仕様と食い違う場合は、こちらを正とする。

### 共通
- 作成は201（`POST /posts`、`POST /photos`、`POST /conversations/{user_id}/messages`）。削除・`PUT`・`POST /auth/logout` は204
- 型・必須項目の誤り（FastAPIの検証エラー）も、422 `invalid_input` の共通本文にそろえる。対応表にないドメイン例外は500 `internal_error`
- 現在時刻は、APIが `now` として渡す。JWTの期限判定と24時間の判定の両方に使う（理由: テストで境界を再現するため）
- 本文（投稿・DM・表示名）は、前後の空白を取り除いてから空・長さを判定する

### 上限（定数。暫定）
| 項目 | 上限 | 定数 |
|---|---|---|
| 表示名 | 50文字 | `DISPLAY_NAME_MAX_LENGTH` |
| 自己紹介 | 300文字 | `BIO_MAX_LENGTH` |
| 投稿本文 | 500文字 | `POST_BODY_MAX_LENGTH` |
| DM本文 | 1000文字 | `MESSAGE_MAX_LENGTH` |
理由: 過大な入力を防ぐ。超過は422

### ユーザー
- `PATCH /users/me`: 指定した項目だけ更新する。自己紹介を消すときは空文字を送る（`null` は「変更しない」）
- `avatar_photo_id`: 自分の写真のみ指定できる（他人の写真は403、存在しなければ404）。アイコンを外す手段は未対応
- 応答に `google_sub` は含めない（理由: Googleの識別子を他人に見せない）

### 写真
- 形式は、申告された Content-Type や拡張子ではなく、中身（先頭のバイト列）で判定する。保存時の拡張子と、配信時の Content-Type も判定結果を使う
- 投稿への添付・アイコンにできるのは自分の写真のみ（他人の写真は403、存在しなければ404）
- アップロードは、上限+1バイトまでしか読まない（理由: 巨大なファイルを丸ごとメモリに載せないため）
- 保存先のディレクトリは環境変数 `PHOTO_DIR`。`../` による保存先の外への抜け出しは拒否する（422）

### 投稿・スレッド・リアクション
- `parent_id` を指定すると返信になる（返信への返信も可）。親が存在しない・削除済みなら404
- `GET /users/{id}/posts` は返信を含まない（タイムラインと同じ扱い）
- 一覧の並びとカーソル: 投稿・フォロー・DM履歴は新しい順で、`cursor` はそれより古いもの。返信一覧だけは古い順で、`cursor` はそれより新しいもの
- カーソルは `created_at`。同じ時刻の項目が複数あると、ページの境目で漏れる可能性がある（許容。理由: ポートフォリオで範囲を絞る）
- `Post` の応答に `reaction_count` と `my_reaction` を含める
- リアクション: 削除済み・存在しない投稿には付けられない（404）。外す操作は冪等で、投稿の存在は見ない

### フォロー・タイムライン
- フォロー中・フォロワーの一覧は、フォローした日時の新しい順
- 自分自身のフォローは422。DBのCHECK制約でも拒否する（二重の防御）
- タイムラインは、フォロー中のユーザーの投稿のみ（自分の投稿・返信・削除済みを含まない）。誰もフォローしていなければ空

### DM
- 自分宛の送信は422。宛先が存在しなければ404
- 削除できるのは送信者のみ（受信者は403）
- 履歴は、自分と相手の間の分だけを取得する。第三者が同じ相手を指定しても、空の一覧になる
- 会話一覧は、ページ分けしない（相手ごとの最新1件を、新しい順に返す）。実装は自分が関わるメッセージを全件読んで絞るので、件数が増えると遅くなる（許容。理由: ポートフォリオで範囲を絞る）

## 未定（後で書く）
- リアクションの種類（テーブル節の「未定」と同じ）。決まるまで `reaction` は種類なし（いいねのみ）とする

# Flutter（frontend）設計（暫定）
方針: アプリは表示と入力だけを担当し、権限・24時間などの規則はAPIで判定する（理由: アプリ側の判定は改ざんされうる。上の「データの流れ」）。
ライブラリは候補。導入時に最新の対応状況を確認する。

## 画面と遷移
| 画面 | 使うAPI | 遷移先 |
|---|---|---|
| ログイン | POST /auth/google | タイムライン |
| タイムライン | GET /timeline、PUT/DELETE reaction | 投稿詳細、投稿作成、プロフィール |
| 投稿作成（返信も同じ画面） | POST /photos、POST /posts | 戻る |
| 投稿詳細（スレッド） | GET /posts/{id}、GET replies、DELETE | 投稿作成（返信）、プロフィール |
| プロフィール | GET /users/{id}、/users/{id}/posts、フォロー系 | フォロー一覧、DM、設定（自分のみ） |
| フォロー中・フォロワー一覧 | GET following / followers | プロフィール |
| 設定 | GET/PATCH /users/me、POST /auth/logout | ログイン（ログアウト時） |
| DM一覧 | GET /conversations | DM（会話） |
| DM（会話） | GET/POST messages、DELETE message | なし |

- 下部タブは「タイムライン・DM一覧・プロフィール（自分）」の3つ（理由: 優先度の高い機能にすぐ行けるようにする）
- 検索ページは対象外（スコープ）。未ログイン時はログイン画面のみ表示（閲覧はログイン済みのみ）

## ディレクトリ構成
```
frontend/lib/
  core/          # APIクライアント、トークン保存、エラー型、定数（24時間などはAPIの値を表示に使うだけ）
  features/
    auth/ users/ posts/ follows/ messages/
      data/          # APIクライアント呼び出し、リポジトリの実装、レスポンスの型変換
      domain/        # 画面で使うモデル、リポジトリのインターフェース
      presentation/  # 画面、ウィジェット、状態管理（Notifier）
  app.dart       # ルーティング、起動時の依存の組み立て
  main.dart      # 起動のみ
frontend/test/   # lib と同じ構成で配置
```
- 理由: 機能単位で分けると、backend の機能（認証→ユーザー→投稿…）と同じ順で作れ、変更が1機能に閉じる
- 写真・リアクション・スレッドは `posts/` に含める（APIの区切りが `/posts` 配下のため）

## 依存ルール
```
presentation → domain ← data
```
- 画面（presentation）はAPIクライアントを直接呼ばず、`domain` のリポジトリ経由で使う
- `data` が `domain` のインターフェースを実装し、`app.dart` で組み立てる
- 理由: テストでAPIを偽物に置き換えられる。backend の依存ルールと向きを揃え、同じ考え方で読める

## 状態管理
- Riverpod（候補）。画面ごとに Notifier を1つ持つ
- 理由: 依存の差し替えがテストで簡単。コード生成（メタプログラミング）は使わない（CLAUDE.md。使う場合は要相談）
- 一覧（タイムライン・返信・DM）は、`next_cursor` を持ち、末尾までスクロールしたら続きを取得（API設計のカーソル式に合わせる）
- 画面の状態は「読み込み中・成功・失敗」の3つで表す

## 認証とトークン
- Googleログイン: `google_sign_in`（候補）でID Tokenを取得し、`POST /auth/google` に送る
- 保存: JWTとリフレッシュトークンは `flutter_secure_storage`（候補）に置く。理由: 端末の安全な領域に保存でき、平文のファイルや SharedPreferences より漏れにくい
- 付与: APIクライアントの共通処理で `Authorization: Bearer` を付ける（各画面に書かない）
- 401を受けたら、リフレッシュトークンで `POST /auth/refresh` を1回だけ実行し、元のリクエストをやり直す
- 更新も401なら、トークンを消してログイン画面へ戻す
- 同時に複数の401が来ても、更新は1回にまとめる（理由: 更新のたびにリフレッシュトークンが入れ替わり、古いものは無効になる。上の「JWTのリフレッシュ」）

## エラー表示
| API | アプリの動作 |
|---|---|
| 401（更新も失敗） | ログイン画面へ |
| 403 | 「権限がありません」と表示 |
| 404 | 「見つかりません」と表示し、一覧から除く |
| 409 | 「削除できる時間を過ぎています」と表示（削除ボタンは非表示にしつつ、APIの結果を正とする） |
| 422 | `error.message` を入力欄の近くに表示 |
| 通信エラー | 再試行ボタンを表示 |

- 削除ボタンの表示判定は、見た目のためだけに `created_at` を使う。拒否はAPIが行う

## 接続先と設定
- APIの接続先URLは、ビルド時の設定（`--dart-define` など）で渡す。コードに直書きしない（「ハードコード禁止なもの」）
- Googleのクライアントシークレットはアプリに持たせない（理由: アプリに入れると取り出せる。ID Tokenの検証はAPI側）
- 開発時のエミュレータ→backend の接続は、上の「決定」（コンテナ節）を参照

## テスト
| 種類 | 対象 | 方法 |
|---|---|---|
| 単体 | リポジトリ、Notifier、トークン更新 | APIクライアントを偽物に置き換える |
| ウィジェット | 画面の表示、入力、エラー表示 | `flutter test`。成功と失敗の両方を書く |
| E2E | しない（暫定。`5how-to-code.md` と揃える） | |

- 実機・エミュレータでの動作確認は手動（理由: CIの範囲を絞る）

## 決定
- 状態管理: Riverpod、ルーティング: go_router、HTTPクライアント: dio（`3techstack.md` に記載）。理由: Flutterで広く使われ、情報が多い

## 未定
- 写真の選択方法（カメラ・ギャラリー）と、アップロード前の縮小
- 画面のデザイン（色、部品）

# githubに上げるの禁止のもの
`.gitignore` で除外する。値は `.env` に書く。

- `.env`: 認証情報をまとめて置く場所。漏れると第三者が操作できる
- Google OAuthのクライアントシークレット: 漏れるとアプリになりすませる
- JWTの署名鍵: 漏れるとトークンを偽造される
- DBのパスワード・接続文字列: 漏れるとDBに直接アクセスされる
- アップロード写真、DBダンプ: ユーザーの個人情報を含む
- `node_modules`、`__pycache__`、ビルド成果物: 再生成でき、容量も大きい

# ハードコード禁止なもの
コードに直書きせず、`.env` か定数にする。

- シークレット類（上記の認証情報・署名鍵・DB接続情報）: コードに残ると履歴からも漏れる
- 外部URL・ポート番号: 環境ごとに変わる
- 24時間などの数値（削除可能時間、ページ上限、写真サイズ上限）: CLAUDE.md の「数値は定数に」。意味を名前で示し、変更箇所を1つにする

# 環境変数
値は `.env` に書く。名前だけを `backend/.env.example` に置く（理由: 必要な変数を共有しつつ、値は漏らさない）。

| 変数 | 内容 |
|---|---|
| `DATABASE_URL` | DBの接続先URL |
| `JWT_SECRET` | JWTの署名鍵 |
| `GOOGLE_CLIENT_ID` | Google OAuthのクライアントID（ID Tokenの `aud` の照合に使う） |
| `PHOTO_DIR` | 写真を保存するディレクトリ（Dockerではボリュームのマウント先） |

- どれかが未設定なら、起動時にエラーにする（理由: 設定漏れのまま動き出さないため）
