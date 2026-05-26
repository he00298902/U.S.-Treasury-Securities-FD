# FDASH — Phase 3 (Crawl + Local LLM)

在 Phase 2(Dagster ETL + DuckDB + FastAPI + React)的基礎上,加入:

- **PMI**(ISM 製造業 / 非製造業 PMI,走 FRED)
- **FOMC statements**(從 federalreserve.gov RSS 發現,抓 HTML 正文)
- **Financial news**(Federal Reserve press RSS feed)
- **本地 LLM 摘要**(vLLM 服務 Qwen2.5-7B-Instruct-AWQ,4-bit 量化,OpenAI-compatible API,輸出繁體中文摘要)

ETL 維持 rsync-style 增量爬取(只爬磁碟上沒有的日期),所有寫檔走 `merge_partitioned`(讀舊檔 → concat → dedupe → 寫回),歷史不會被截短。

---

## Architecture

```
                     ┌─────────────────────────────┐
                     │ Dagster Schedule            │
                     │ 16:00 Asia/Taipei weekdays  │
                     └──────────────┬──────────────┘
                                    │ materialize
        ┌───────────────┬───────────┴─────┬─────────────────┐
        │               │                 │                 │
   ┌────▼─────┐    ┌────▼─────┐    ┌──────▼──────┐    ┌────▼──────┐
   │  yields  │    │ CPI/PMI  │    │    FOMC     │    │   News    │
   │ (FRED)   │    │ (FRED)   │    │ (RSS+HTML)  │    │  (RSS)    │
   └────┬─────┘    └────┬─────┘    └──────┬──────┘    └────┬──────┘
        └─────────┬─────┘                 │                │
                  │                       │                │
            ┌─────▼───────┐               │                │
            │ parquet     │               │                │
            │ /fred/...   │               │                │
            └─────┬───────┘               │                │
                  │                ┌──────▼──────┐  ┌──────▼──────┐
                  │                │ /fomc/...   │  │ /news/...   │
                  │                │  HTML+meta  │  │  parquet    │
                  │                └──────┬──────┘  └──────┬──────┘
                  │                       │                │
                  │                       └───────┬────────┘
                  │                               │
                  │                       ┌───────▼────────┐
                  │                       │ Ollama LLM     │
                  │                       │ qwen2.5:7b     │
                  │                       │ summarize zh   │
                  │                       └───────┬────────┘
                  │                               │
                  │                       ┌───────▼────────┐
                  │                       │ /summaries/... │
                  │                       │   parquet      │
                  │                       └───────┬────────┘
                  │                               │
                  └───────────────┬───────────────┘
                                  │
                            ┌─────▼──────┐
                            │ DuckDB     │
                            │ read_parquet
                            └─────┬──────┘
                                  │
                            ┌─────▼──────┐
                            │ FastAPI    │
                            └─────┬──────┘
                                  │ JSON
                            ┌─────▼──────────┐
                            │ Vite + React   │
                            │ YieldCurve     │
                            │ InflationChart │
                            │ PMIChart       │
                            │ FOMCPanel      │
                            │ NewsPanel      │
                            └────────────────┘
```

---

## What's new vs Phase 2

| 區塊        | Phase 2 已有                                           | Phase 3 加上                                                                    |
| ----------- | ------------------------------------------------------ | ------------------------------------------------------------------------------- |
| ETL sources | FRED yields (DGS\*), FRED CPI (CPI\*)                  | + ISM PMI (NAPMPI, NAPMNMI), FOMC HTML, Fed press RSS                           |
| ETL assets  | `yield_series_parquet`, `inflation_series_parquet` | +`pmi_series_parquet`, `fomc_documents`, `news_items`, `news_summaries` |
| Storage     | `data/fred/{series}/{year}.parquet`                  | +`data/fomc/`, `data/news/`, `data/summaries/`                            |
| LLM         | —                                                     | vLLM (OpenAI-compat) → Qwen2.5-7B-Instruct-AWQ                                 |
| Backend     | `/api/yields/*`, `/api/inflation`, `/api/etl/*`  | +`/api/pmi`, `/api/fomc/*`, `/api/news`                                   |
| Frontend    | YieldCurve, InflationChart, EtlStatus                  | + PMIChart, FOMCPanel, NewsPanel                                                |
| Schedule    | `0 16 * * 1-5` UTC                                   | `0 16 * * 1-5` **Asia/Taipei**                                          |

---

## Key Decisions (locked in this phase)

| 項目      | 選用                                                          | 理由                                                                                                             |
| --------- | ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| LLM stack | **vLLM + `Qwen/Qwen2.5-7B-Instruct-AWQ`** (4-bit AWQ) | 16GB VRAM 跑得動(模型 ~5GB + KV cache + 啟用 ~3GB);OpenAI-compatible API,容易換 client;Qwen 2.5 中文能力業界頂級 |
| LLM port  | **vLLM 起在 `:8001`**(不是預設 `:8000`)             | 避開 FastAPI backend 佔用的 `:8000`,程式預設讀 `http://localhost:8001/v1`                                    |
| FOMC      | **抓 HTML statement,不抓 PDF**                          | 連結固定、無 anti-bot、不需要 `pdfplumber`;Minutes/projections 之後再加                                        |
| News      | **federalreserve.gov RSS feed**(`press_all`)          | 設計給機器讀的,合法、零反爬;不碰 investing.com/Cloudflare 站                                                     |
| PMI       | **FRED 系列 NAPMPI / NAPMNMI**                          | ISM 報告本體付費,但 headline number 在 FRED 上有,走既有 fetcher 邏輯                                             |
| Schedule  | `execution_timezone="Asia/Taipei"`                          | Phase 2 那個 16:00 UTC 對台北 = 凌晨 00:00,與「美股收盤後」不符                                                  |

---

## Layout

```
toy_test_phase_3/
├── README.md                          ← 本文
├── .gitignore
├── data/                              ← 由 ETL 寫入,gitignored
│   ├── fred/{DGS*|CPI*|NAPMPI|NAPMNMI}/{year}.parquet
│   ├── fomc/{YYYY-MM-DD}.parquet      ← FOMC statements
│   ├── news/{year}-{month}.parquet    ← 新聞 raw
│   └── summaries/{year}-{month}.parquet  ← LLM 中文摘要
├── etl/
│   ├── pyproject.toml
│   ├── fdash_etl/
│   │   ├── __init__.py
│   │   ├── config.py                  ← + ollama_url, ollama_model
│   │   ├── io.py                      ← merge_partitioned + existing_max_date
│   │   ├── fetchers.py                ← yield/inflation/pmi (FRED, incremental)
│   │   ├── crawlers/                  ← NEW
│   │   │   ├── __init__.py
│   │   │   ├── fomc.py                ← RSS 發現 + httpx + BeautifulSoup
│   │   │   └── news_rss.py            ← feedparser
│   │   ├── llm/                       ← NEW
│   │   │   ├── __init__.py
│   │   │   └── summarize.py           ← OpenAI-compatible /v1/chat/completions client (vLLM)
│   │   ├── assets.py                  ← yields/CPI + pmi/fomc/news/summaries
│   │   └── definitions.py             ← schedule + Asia/Taipei timezone
│   └── tests/
│       └── test_assets.py
├── backend/
│   ├── .env                           ← USE_REAL_DATA, FRED_API_KEY, OLLAMA_URL/MODEL
│   ├── requirements.txt
│   └── app/
│       ├── config.py                  ← Settings: data_dir, use_real_data, fred_api_key
│       ├── main.py                    ← include 6 routers
│       ├── db.py                      ← DuckDB queries (yields/inflation/pmi/fomc/news/etl)
│       └── routers/
│           ├── yields.py, inflation.py, etl.py    (既有)
│           └── pmi.py, fomc.py, news.py           (新增)
└── frontend/
    ├── package.json, vite.config.ts, tsconfig.json, index.html
    └── src/
        ├── main.tsx, App.tsx, api.ts
        └── components/
            ├── YieldCurve.tsx, InflationChart.tsx, EtlStatus.tsx  (既有)
            └── PMIChart.tsx, FOMCPanel.tsx, NewsPanel.tsx          (新增)
```

---

## Data Schemas

### `data/fred/{series}/{year}.parquet`

| col    | type      | note                      |
| ------ | --------- | ------------------------- |
| date   | timestamp | 觀測日                    |
| series | string    | FRED series ID            |
| value  | float64   | 利率 / CPI level / PMI 值 |

### `data/fomc/{YYYY-MM-DD}.parquet`(每場會議一檔)

| col          | type      | note                                  |
| ------------ | --------- | ------------------------------------- |
| meeting_date | timestamp | FOMC 會議日                           |
| title        | string    | 來自 RSS entry                        |
| url          | string    | federalreserve.gov press release link |
| html         | string    | 原 HTML(保留供 debug)                 |
| text         | string    | 純文字 body(BeautifulSoup 抽出)       |
| fetched_at   | timestamp | 爬取時間 UTC                          |

### `data/news/{year}-{month}.parquet`

| col          | type      | note                      |
| ------------ | --------- | ------------------------- |
| id           | string    | sha1(url),做 dedup key    |
| published_at | timestamp | RSS `published`         |
| title        | string    |                           |
| url          | string    |                           |
| summary_en   | string    | RSS `summary`(可能為空) |
| source       | string    | e.g. "fed_press"          |
| fetched_at   | timestamp |                           |

### `data/summaries/{year}-{month}.parquet`

| col          | type      | note                                                    |
| ------------ | --------- | ------------------------------------------------------- |
| id           | string    | 對應 news/fomc 的 id                                    |
| source_kind  | string    | "fomc" or "news"                                        |
| source_date  | timestamp | meeting_date 或 published_at                            |
| title        | string    |                                                         |
| url          | string    |                                                         |
| summary_zh   | string    | LLM 產出的繁體中文摘要(100 字內,聚焦利率/通膨/債市影響) |
| model        | string    | e.g. "Qwen/Qwen2.5-7B-Instruct-AWQ"                     |
| generated_at | timestamp |                                                         |

---

## API Endpoints

```
既有
  GET  /health                          → {status, mode, data_dir, data_dir_exists}
  GET  /api/yields/curve                → 11 個天期的最新利率
  GET  /api/inflation?years=N           → CPI / Core CPI YoY (N 年)
  GET  /api/etl/status                  → 列出所有 parquet 檔的 row count + mtime

新增
  GET  /api/pmi?months=N                → NAPMPI / NAPMNMI 過去 N 個月
  GET  /api/fomc/latest                 → 最新一份 FOMC statement + 中文摘要
  GET  /api/fomc/list?limit=N           → 最近 N 份 FOMC statements 標題列表
  GET  /api/news?days=N                 → 最近 N 天新聞(含摘要,缺則 null)
```

---

## Setup

### 0. Prerequisites

| 項目                  | 版本/要求                          | 檢查                                                                  |
| --------------------- | ---------------------------------- | --------------------------------------------------------------------- |
| Python                | ≥ 3.11                            | `python --version`                                                  |
| Node                  | ≥ 20                              | `node --version`                                                    |
| **WSL2 + CUDA** | Ubuntu 22.04+,NVIDIA driver ≥ 535 | vLLM 不原生支援 Windows。要嘛 WSL2 + CUDA 跑、要嘛用官方 Docker image |
| **GPU**         | NVIDIA, ≥ 16 GB VRAM              | 7B AWQ 約 5GB 模型 + 3GB KV cache;14B AWQ 需要 ~15GB,16GB 會很緊      |
| FRED API key          | —                                 | https://fred.stlouisfed.org/docs/api                                  |

### 1. vLLM 起服務(在 WSL2 或 Docker 內)

```bash
# 在 WSL2 (Ubuntu) 內
python -m venv ~/.venvs/vllm
source ~/.venvs/vllm/bin/activate
pip install vllm

# 啟動 OpenAI-compatible server,監聽 8001(避開 FastAPI 的 8000)
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ \
    --port 8001 \
    --quantization awq_marlin \
    --max-model-len 4096 \
    --gpu-memory-utilization 0.85
```

**或** 用 Docker(等效,在 Windows 直接執行):

```powershell
docker run --gpus all --rm -p 8001:8000 `
    -v $env:USERPROFILE\.cache\huggingface:/root/.cache/huggingface `
    vllm/vllm-openai:latest `
    --model Qwen/Qwen2.5-7B-Instruct-AWQ `
    --quantization awq_marlin `
    --max-model-len 4096
```

第一次跑會從 HuggingFace 下載模型(~5GB),之後從 cache 載入很快。

驗證:`curl http://localhost:8001/v1/models` 看到 `Qwen/Qwen2.5-7B-Instruct-AWQ`。

### 2. ETL 環境

```powershell
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\etl
# 用既有 venv(E:\.venv 或自建均可,只要是 Python 3.11+)
pip install -e ".[dev]"
pip install httpx beautifulsoup4 lxml feedparser
```

### 3. Backend 環境

```powershell
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\backend
pip install -r requirements.txt
```

### 4. 環境變數

**`backend/.env`** 與(可選)**`etl/.env`** 兩處共用同一份內容:

```dotenv
USE_REAL_DATA=1
FRED_API_KEY=<your_key>
LLM_BASE_URL=http://localhost:8001/v1
LLM_MODEL=Qwen/Qwen2.5-7B-Instruct-AWQ
LLM_API_KEY=EMPTY
# DATA_DIR= 留空 = 用預設 phase_3/data/
```

### 5. (建議) 持久化 Dagster instance

```powershell
$env:DAGSTER_HOME = "E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\.dagster_home"
mkdir $env:DAGSTER_HOME -Force
```

不設的話 `dagster dev` 用 tmpdir,schedule 開關狀態每次重啟會丟失。

---

## Run

開三個 terminal:

```powershell
# Terminal 1 — ETL
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\etl
dagster dev     # http://localhost:3000

# Terminal 2 — Backend
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 3 — Frontend
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\frontend
npm run dev     # http://localhost:5173
```

### 第一次跑

1. 開 Dagster UI(3000),Materialize 全部 asset 一次,看到 `data/` 下 parquet 生出來
2. 打開 http://localhost:5173 → 5 個圖/面板都該有內容
3. `news_summaries` 第一次跑會比較慢(vLLM 推論每篇 ~1–3 秒於 7B AWQ)
4. 到 Automation → Schedules,把 `daily_schedule` 切 ON,**它會在 Asia/Taipei 每天 16:00** 自動跑

### 後續跑(rsync 行為驗證)

同一天再 Materialize 一次,各 asset 的 log 應該顯示「fetched 0 rows」或「nothing new」 — 因為 [existing_max_date](etl/fdash_etl/io.py#L12) 偵測到磁碟已含當天資料。

---

## Test

```powershell
# ETL 測試(materialize 到 tmpdir + 驗 schema + 驗檔數)
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\etl
python -m pytest tests/ -v

# Backend 測試
cd E:\U.S.-Treasury-Securities-FD\toy_test_phase_3\backend
python -m pytest tests/ -v
```

---

## Known limitations(Phase 3 toy 階段刻意接受)

1. **FRED 歷史修正不會自動回追**:rsync 邏輯只往 `last_date + 1` 抓。如要捕捉 FRED 對近期數字的 revision,把 [_incremental_start](etl/fdash_etl/fetchers.py#L64) 裡 `last + 1` 改成 `last - 7`(覆蓋窗會被 `merge_partitioned` 的 dedupe 處理)
2. **PDF 沒抓**:FOMC minutes / projections 是 PDF,本期不解析。未來要加 `pdfplumber` 並寫 `crawlers/fomc_pdf.py`
3. **新聞來源只一個**:目前僅 Fed press feed。要擴充直接在 [crawlers/news_rss.py](etl/fdash_etl/crawlers/news_rss.py) 的 `FEEDS` list 加 URL,merge 邏輯會自動 dedup
4. **vLLM 模型用 7B-AWQ**:摘要品質夠用但不完美;升級到 14B-AWQ 改 `LLM_MODEL=Qwen/Qwen2.5-14B-Instruct-AWQ`,需要 16GB VRAM 大部分;若有 24GB+ 可考慮非量化版本 `Qwen/Qwen2.5-7B-Instruct`
5. **News 摘要做完整批時間長**:RSS 每天約 5–20 則,首次 backfill 多時可能跑 5–10 分鐘。後續每天增量約 30–90 秒

---

## Roadmap (Phase 4)

- IBKR TWS API(即時報價)
- Sentiment 分數(從 LLM 摘要再生一輪 score)
- Vector store 對 FOMC + Minutes 做歷史比對
