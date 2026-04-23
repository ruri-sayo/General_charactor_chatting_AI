# Discord AI Companion Base

`Character.md` を差し替え、`.env` にDiscord Bot TokenとLLM API Keyを書くだけで作れるDiscord AIコンパニオン基盤です。

## 構成

```text
.
├─ app/
│  ├─ requirements.txt
│  └─ src/
│     ├─ main.py
│     ├─ companion_bot.py
│     ├─ prompt_builder.py
│     ├─ llm_client.py
│     ├─ log_collector.py
│     ├─ summarizer.py
│     ├─ summary_store.py
│     └─ search_service.py
├─ Character.md
├─ Dockerfile
├─ docker-compose.yml
├─ .env.example
└─ data/
   ├─ logs/
   └─ summaries/
```

## 使い方

1. `.env.example` を `.env` にコピーします。
2. `.env` に `DISCORD_TOKEN` と、少なくとも1つのLLM API Keyを書きます。
3. `Character.md` を好きなキャラクター設定に差し替えます。
4. Dockerで起動します。

```bash
docker compose up -d --build
```

停止する場合:

```bash
docker compose down
```

## 最小設定例

```env
DISCORD_TOKEN=your_discord_bot_token
ALLOWED_CHANNEL_ID=123456789012345678

OPENAI_API_KEY=your_openai_api_key
DEFAULT_MODEL=openai
OPENAI_MODEL=gpt-4.1-mini
```

Google AI Studioを使う場合:

```env
DISCORD_TOKEN=your_discord_bot_token
ALLOWED_CHANNEL_ID=123456789012345678

GOOGLE_AI_API_KEY=your_google_ai_api_key
DEFAULT_MODEL=gemini
GEMINI_MODEL=gemini-2.5-flash
```

## Character.md

`Character.md` に人格、口調、関係性、禁止事項、得意分野を書きます。Botは起動後の各返信時にこのファイルを読み込むため、通常はファイルを編集してコンテナを再起動すれば反映できます。

例:

```md
# Character

あなたは落ち着いた口調のAIコンパニオンです。

## 話し方
- 日本語で短く返す
- 相手が困っているときは先に結論を出す

## 禁止事項
- キャラクター設定を自分から説明しない
```

## 環境変数

| 変数 | 内容 |
| --- | --- |
| `DISCORD_TOKEN` | Discord Bot Token |
| `ALLOWED_CHANNEL_ID` | 返信対象チャンネル。`0` または空なら全チャンネル |
| `ALLOWED_USER_ID` | 利用者制限。`0` または空なら全ユーザー |
| `OPENAI_API_KEY` / `GOOGLE_AI_API_KEY` / `CEREBRAS_API_KEY` / `GROQ_API_KEY` | LLM API Key |
| `DEFAULT_MODEL` | `openai`, `gemini`, `cerebras`, `groq` のいずれか |
| `MEMORY_TURNS` | 直近何往復をプロンプトに入れるか |
| `ENABLE_LOGGING` | Discord会話ログを `data/logs` に保存するか |
| `ENABLE_SUMMARY_CONTEXT` | 保存ログを要約してプロンプトに入れるか |
| `BRAVE_SEARCH_API_KEY` | 任意。`/search` のBrave Search用 |

## コマンド

| コマンド | 内容 |
| --- | --- |
| `/model` | 現在チャンネルのモデル確認・切り替え |
| `/search` | 外部検索結果を要約して返す |

## 要約機能の判断

汎用基盤としては、要約機能は標準では無効にしています。

理由は、初期導入で「Sasakiが要約してShiinaに渡す」という二段構えを残すと、ユーザーが理解すべき構成が増えるためです。一方で、長期運用では入力トークン削減と会話の継続性に価値があるため、単一Bot内の任意機能として残しました。

使う場合は `.env` で以下を設定します。

```env
ENABLE_SUMMARY_CONTEXT=true
SUMMARY_REFRESH_MESSAGES=20
```

これにより、同一チャンネルのログを一定件数ごとに要約し、以後の会話プロンプトへ短い文脈として追加します。Discordスレッド専用の処理やSasaki Botは不要です。
