# ドメインは何か
- ユーザー: Google認証でログイン、プロフィール、設定。閲覧はログイン済みのみ
- 投稿: 本文と写真(任意)のセット。投稿から24時間以内のみ削除可
- スレッド: 他ユーザーの投稿に対する投稿(投稿の親子関係)
- フォロー: ユーザー間の関係(フォローする側・される側)
- リアクション: 投稿に対する反応
- メッセージ(DM): ユーザー間。投稿から24時間以内のみ削除可。承認制かは未定
- 通知: 未定
- 安全(ブロック・通報): 未定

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
`created_at` から24時間以内か確認（超過なら409か422。24時間は定数）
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
reactionsに登録。同じ `(user_id, post_id)` が既にあれば、上書きか拒否（未定）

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
- 24時間超過の削除: 409か422（`## 未定（後で書く）` のエラーコードと同時に決める）

### 未決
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
todos：ノートに書いて考える

- テーブルどうする？
  - 投稿テーブル、
    - これに対する投稿は？？
  - allユーザ　id ユーザ名
  - ユーザテーブル、主のidとフォロワーid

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
| kind | 文字列 | NOT NULL。種類は未定（いいねのみなら固定値） |
| created_at | 日時 | NOT NULL |

- PK: `(user_id, post_id)`（理由: 1人1投稿に1つ）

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

#### 関係
- users 1 — N posts / photos / messages（送信・受信）
- users N — N users（follows）
- users N — N posts（reactions）
- posts 1 — N posts（parent_id）

#### 未定
- ユーザー設定の項目（`settings` を別テーブルにするか、users に列を足すか）
- リアクションの種類
- DB製品（`3techstack.md` で決める）


## 非同期処理
なしの予定

## ログイン、認証認可のフロー

## Dockerとかコンテナとか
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

### 未決
- 開発時にアプリから backend へつなぐ方法（エミュレータ用のホスト名など）
- HTTPS化の方法（ローカル開発では HTTP でよいか）

## CI


自動テスト

静的解析	動かさずに、書き間違いを探す	つづりを間違えた変数がある
単体テスト	部品1つを確かめる	税の計算が合っている
結合テスト	部品をつないで確かめる	計算した金額が注文データに保存される
E2Eテスト	利用者と同じように最初から最後まで操作する	商品を選んで購入を完了できる


リンター	使っていない変数、バグになりやすい書き方	ESLint(JavaScript)、Ruff(Python)
型チェック	数値の場所に文字列を渡す、などの誤り	TypeScript(tsc)、mypy(Python)
フォーマッター	字下げや改行などの見た目の乱れ	Prettier、ruff format
セキュリティ解析	脆弱性になりうる書き方	CodeQL、Semgrep

CLAUDE.mdを元にしたチェックも検討

### 自動テストの設計（暫定）
GitHub Actions で実行する。`3techstack.md` の構成（backend: Python+PostgreSQL、frontend: Flutter）が前提。

#### 実行タイミング
- `develop` と `main` への push、およびそれらへのPR
- 理由: `main` へ直接pushしない運用（CLAUDE.md）なので、マージ前にPRで検出する

#### jobの分け方
上のメモ「buildと自動テストはjobを分ける」に従う。理由: 失敗の原因（ビルドか、テストか）がすぐ分かる。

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

#### CLAUDE.md を元にしたチェック（上のメモの答え）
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




## テスト設計、戦略？？

# API設計

投稿API
タイムライン見るAPI
ユーザー見るAPI


- api設計も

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

## 未定（後で書く）
- リクエスト/レスポンスの型
- エラーコード（未ログイン401、権限なし403、存在なし404、24時間超過 409 or 422）
- 写真の上限（サイズ・形式）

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
