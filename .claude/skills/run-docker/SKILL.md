---
name: run-docker
description: Dockerで db・backend・frontend の3コンテナをまとめて起動する手順(docker compose)。「rundocker」「Dockerで起動」「コンテナで動作確認」と頼まれたときに使う。
disable-model-invocation: false
---

# Dockerで起動(run-docker)

結論: プロジェクト直下に `.env` を作り、`docker compose up --build -d` を実行して、http://localhost:3000 を開く。コマンドはPowerShell用。

## 構成

```
ブラウザ ─▶ frontend(:3000) ─▶ backend(:8000) ─▶ db(PostgreSQL、:5432はコンテナ内のみ)
```

- 定義は `docker-compose.yml`。3つを1コマンドで起動できるのが、Dockerを使う理由。
- dbのデータは volume `db-data` に残る。理由: コンテナを作り直しても、保存した記事が消えないため。
- backend は db が `healthy` になってから起動する。理由: DBが受付前だと接続に失敗するため。
- dbのポートはホストに公開していない。ホストから直接つなぐ場合は `docker compose exec db psql -U <POSTGRES_USER> <POSTGRES_DB>`。

## 手順

### 0. 準備(初回だけ)

1. Docker Desktop を起動する。理由: 起動していないと `docker` コマンドがDockerエンジンに繋がらないため。
2. プロジェクト直下(`docker-compose.yml` と同じ場所)に `.env` を作る。理由: 秘密情報はGitに入れず、composeが `.env` から読むため。

```
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<好きなパスワード>
POSTGRES_DB=news
GEMINI_API_KEY=<Geminiのキー>
SCHEDULE_CRON=<cron式。例: 0 6 * * *>
```

- 5項目のどれかが無いと、composeがエラーで止まる(`.env に設定してください`)。理由: 設定漏れのまま起動させないため。
- `DATABASE_URL` は書かない。composeが上の値から組み立てて backend に渡す。
- `.env` は `.gitignore` で除外済み。

### 1. 起動

```powershell
cd C:\Users\sorat\project\AISermerizeEnglishNews
docker compose up --build -d
```

| 部分 | 意味と理由 |
| --- | --- |
| `--build` | コードを変えた後に、イメージを作り直すため。付けないと古いイメージで動く |
| `-d` | 裏で動かし、ターミナルを空けるため |

初回はイメージ作成に数分かかる。

### 2. 確認

```powershell
docker compose ps
```

3つとも `running`(dbは `healthy`)であることを確かめる。次に以下を開く。

- 画面: http://localhost:3000
- API一覧: http://localhost:8000/docs

### 3. ログを見る

```powershell
docker compose logs -f backend
```

`backend` は `db` / `frontend` にも変えられる。`Ctrl + C` で、ログ表示だけ止まる(コンテナは動き続ける)。

### 4. 記事の取得と要約を手動で動かす

```powershell
docker compose exec backend uv run --no-dev python run_scheduler.py
```

- 理由: backend のコンテナは API(uvicorn)だけを起動するので、取得と要約は自動では走らないため。`SCHEDULE_CRON` に従う実行は、cron側から `run_scheduler.py` を呼ぶ想定。
- 実行すると Gemini API を呼ぶ(料金と回数制限の対象)。

### 5. 停止・片付け

```powershell
docker compose down        # 停止して、コンテナを消す(データは残る)
docker compose down -v     # さらに volume も消す(保存した記事も消える)
```

- `-v` は、DBを空から作り直したいときだけ使う。理由: 記事のデータが戻せなくなるため。

## 変更したときの反映

| 変更 | やること |
| --- | --- |
| backend / frontend のコード | `docker compose up --build -d` |
| `.env` | `docker compose up -d`(値が変わったコンテナだけ作り直される) |
| `POSTGRES_*` を変えた | `docker compose down -v` のあと起動し直す。理由: DBの初期設定は、データが空の初回起動でしか反映されないため |

## Claudeが起動する場合

- `.env` が無ければ、作らずに利用者に伝える。理由: パスワードとAPIキーは利用者だけが知る秘密情報のため。既にある `.env` は上書きしない。
- `docker compose up --build -d` は `-d` 付きなので、通常の実行でよい。
- 起動後に `docker compose ps` で3つの状態を見て、http://localhost:8000/docs と http://localhost:3000 が応答することを確かめてから報告する。理由: コマンドが終わっただけでは、アプリが動いているか分からないため。
- `down -v` は、利用者に確認してから実行する。理由: データが消えるため。
- 止めるのは、自分で起動したコンテナだけにする。

## うまく動かないとき

| 症状 | 対処 |
| --- | --- |
| `.env に設定してください` で止まる | 該当の項目を `.env` に足す |
| `docker` がエンジンに繋がらない | Docker Desktop を起動し、立ち上がるまで待つ |
| backend が起動直後に落ちる | `docker compose logs backend` で原因を見る。`DATABASE_URL` や `GEMINI_API_KEY` の欠落が多い |
| `POSTGRES_PASSWORD` を変えたのにDBに入れない | volume に古い設定が残っている。`docker compose down -v` で作り直す |
| ポート3000/8000が使用中 | 別のプロセス(`npm run dev` や `uvicorn` を手で起動したもの)が使っていないか確認して止める |
