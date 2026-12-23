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
| storage_path | 文字列 | NOT NULL。保存先は未定（`1requirements.md` の写真） |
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

## Get

## 非同期処理
なしの予定

## ログイン、認証認可のフロー

## Dockerとかコンテナとか

## CI

buildと自動テストはjobを分ける
build：


自動テスト
静的解析：
リンター：Ruff（python用）

静的解析	動かさずに、書き間違いを探す	つづりを間違えた変数がある
単体テスト	部品1つを確かめる	税の計算が合っている
結合テスト	部品をつないで確かめる	計算した金額が注文データに保存される
E2Eテスト	利用者と同じように最初から最後まで操作する	商品を選んで購入を完了できる


リンター	使っていない変数、バグになりやすい書き方	ESLint(JavaScript)、Ruff(Python)
型チェック	数値の場所に文字列を渡す、などの誤り	TypeScript(tsc)、mypy(Python)
フォーマッター	字下げや改行などの見た目の乱れ	Prettier、ruff format
セキュリティ解析	脆弱性になりうる書き方	CodeQL、Semgrep

CLAUDE.mdを元にしたチェックも検討




## テスト設計、戦略？？

# API設計

投稿API
タイムライン見るAPI
ユーザー見るAPI


- api設計も

## 前提（暫定）
- 認証: Google ID Token を検証し、自前のJWTを発行。以降は `Authorization: Bearer` で認証（理由: モバイル(iOS/Android)でCookie運用を避ける）
- 閲覧はログイン済みのみ（要件）。そのため `POST /auth/google` 以外は全て要認証
- 一覧はカーソル式ページネーション `?cursor=&limit=`（理由: 投稿追加でずれない）
- DMの承認制はなし（暫定。承認制にする場合は申請・承認APIを追加）
- パスの接頭辞は `/api/v1`

## エンドポイント

### 認証
| メソッド | パス | 内容 |
|---|---|---|
| POST | /auth/google | Google ID Tokenを検証しJWT発行 |
| POST | /auth/logout | ログアウト |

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
- 写真の上限（サイズ・形式・保存先）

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
