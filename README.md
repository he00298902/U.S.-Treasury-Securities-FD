# FDASH — Financial Dashboard

互動式金融儀表板：自動爬取殖利率 / 通膨 / PMI / Fed / 信用利差 / 新聞，並在前端互動式呈現。

---

## Architecture

```
                         ┌──────────────┐
       ┌─────────────────┤  Dagster ETL │  (Phase 2)
       │ schedule        └──────┬───────┘
       │                        │ writes parquet
  ┌────▼─────┐  fredapi   ┌─────▼─────────────────┐
  │  FRED    │◀───────────┤  Sources               │
  └──────────┘            │  - fredapi (price)     │
  ┌──────────┐  yfinance  │  - yfinance (price)    │
  │  Yahoo   │◀───────────┤  - crawler (news/PDF)  │
  └──────────┘            └─────┬─────────────────┘
                                │
                          ┌─────▼──────┐
                          │ tmp_data/  │  (Phase 1)
                          │ data/      │  (Phase 2, partition by year)
                          │ + DuckDB   │
                          └─────┬──────┘
                                │ query
                          ┌─────▼──────┐
                          │ FastAPI    │
                          └─────┬──────┘
                                │ JSON
                          ┌─────▼──────┐
                          │ Vite+React │
                          │   +TS      │
                          └────────────┘
```

---

## Tech Stack

| Layer       | Tooling                                              |
|-------------|------------------------------------------------------|
| Frontend    | Vite + React 18 + TypeScript, Recharts, react-query  |
| Backend     | FastAPI, pydantic-settings                           |
| Sources     | fredapi, yfinance, httpx (crawl)                     |
| Storage     | Parquet (pyarrow) + DuckDB（Phase 2）                 |
| ETL         | Dagster（Phase 2）                                    |
| Inference   | Local Ollama (Gemma3 / Qwen3) for news（Phase 3）     |
| Brokerage   | Interactive Brokers TWS API（Phase 4）                |

---

## Phases

- **Phase 1 — Toy test (current)**：FastAPI 直連 fredapi/yfinance，落地 parquet 到 `tmp_data/`，前端拉 4 條 router 出圖。
- **Phase 2 — ETL**：Dagster 排程把 sources 寫到 `data/{source}/{series}/{year}.parquet`，FastAPI 改用 DuckDB 查 parquet。
- **Phase 3 — Crawl + LLM**：ISM/S&P PMI、FOMC PDF、經濟日曆、新聞摘要（Ollama 本地推論 Gemma3 / Qwen3）。
- **Phase 4 — IBKR**：盈透 API 取證券即時資料、下單介面。

---

## Data Sources (Phase 1)

| Topic     | Series ID                                                                | Source   |
|-----------|--------------------------------------------------------------------------|----------|
| Yields    | DGS1MO, DGS3MO, DGS6MO, DGS1, DGS2, DGS3, DGS5, DGS7, DGS10, DGS20, DGS30 | FRED     |
| Spreads   | T10Y2Y, T10Y3M                                                            | FRED     |
| CPI       | CPIAUCSL, CPILFESL                                                        | FRED     |
| PCE       | PCEPI, PCEPILFE                                                           | FRED     |
| Sticky    | CORESTICKM159SFRBATL                                                      | FRED     |
| Breakeven | T5YIE, T10YIE, T5YIFR                                                     | FRED     |
| Fed       | DFEDTARU, DFEDTARL, EFFR, IORB                                            | FRED     |
| Credit    | BAMLC0A0CM (IG OAS), BAMLH0A0HYM2 (HY OAS)                                | FRED     |
| MOVE      | ^MOVE                                                                     | yfinance |

---

## Layout

```
US_FD/
├─ README.md
├─ .gitignore
├─ tmp_data/                       # Phase 1 暫存 parquet（路徑由 .env 控制）
│   ├─ fred/
│   │   └─ DGS10/2026.parquet ...
│   └─ yfinance/
│       └─ ^MOVE/2026.parquet
├─ backend/
│   ├─ .env                        # FRED_API_KEY、TMP_DATA_DIR
│   ├─ pyproject.toml
│   └─ app/
│       ├─ main.py                 # FastAPI entry，掛 CORS、註冊 router
│       ├─ config.py               # pydantic-settings 讀 .env
│       ├─ storage.py              # 讀寫 parquet + 過期判斷
│       ├─ series.py               # 統一定義 FRED/YF series ID
│       ├─ sources/
│       │   ├─ fred.py             # fredapi 包裝
│       │   └─ yf.py               # yfinance 包裝
│       └─ routers/
│           ├─ yields.py
│           ├─ inflation.py
│           ├─ fed.py
│           └─ credit.py
└─ frontend/
    ├─ package.json
    ├─ vite.config.ts              # proxy /api → http://localhost:8000
    ├─ index.html
    └─ src/
        ├─ main.tsx
        ├─ App.tsx
        ├─ api.ts                  # axios + react-query
        ├─ components/
        │   ├─ YieldCurve.tsx
        │   ├─ SpreadChart.tsx
        │   ├─ InflationChart.tsx
        │   ├─ FedCorridor.tsx
        │   └─ CreditChart.tsx
        └─ pages/Dashboard.tsx
```

---

## Quick Start (Phase 1 toy test)

### 0. Prerequisites

| 項目          | 說明                                                               | 檢查                  |
|---------------|--------------------------------------------------------------------|------------------------|
| Python ≥ 3.11 | 建議用 venv，不要動全域                                            | `python --version`     |
| Node ≥ 20     | Vite 7 需要                                                        | `node --version`       |
| FRED API Key  | 免費註冊：https://fred.stlouisfed.org/docs/api/api_key.html       | —                      |

### 1. Backend

```powershell
cd "E:\U.S. Treasury Securities\US_FD\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install fastapi "uvicorn[standard]" fredapi yfinance pandas pyarrow python-dotenv pydantic-settings

# 編輯 .env，填入：
#   FRED_API_KEY=xxxxxxxxxxxxxxxx
#   TMP_DATA_DIR=E:\U.S. Treasury Securities\US_FD\tmp_data

uvicorn app.main:app --reload --port 8000
```

驗收：開 `http://localhost:8000/docs` 看到 Swagger，呼叫 `GET /api/yields/curve` 回傳 JSON。

### 2. Frontend

```powershell
cd "E:\U.S. Treasury Securities\US_FD\frontend"
npm install
npm run dev
```

驗收：開 `http://localhost:5173` 看到四張圖（殖利率曲線 / 通膨 / Fed 走廊 / 信用利差）。

### 3. Cache behavior (toy 版)

- 第一次呼叫 → 從 FRED/YF 抓 → 寫進 `tmp_data/<source>/<series>.parquet` → 回傳 JSON。
- 24 小時內再次呼叫 → 直接讀 parquet，不打外部 API。
- 強制重抓：刪檔 or 加 query `?refresh=1`。

---

## API Endpoints (Phase 1)

```
GET /api/yields/curve                        # 各天期最新值（殖利率曲線）
GET /api/yields/history?series=DGS10&years=5
GET /api/yields/spread?name=T10Y2Y&years=5
GET /api/inflation?years=5                   # CPI / Core / PCE / CorePCE / Sticky 同圖
GET /api/inflation/breakeven?years=5
GET /api/fed/corridor?years=2                # DFEDTARU / DFEDTARL / EFFR
GET /api/credit?years=5                      # IG OAS / HY OAS / MOVE
```

---

## Roadmap

- [x] Phase 1 — Toy test（殖利率 / 通膨 / Fed / 信用）
- [ ] Phase 2 — Dagster ETL + DuckDB 查詢層
- [ ] Phase 3 — PMI / FOMC PDF / 經濟日曆 / 新聞爬蟲 + 本地 LLM 摘要
- [ ] Phase 4 — IBKR 盈透 API 即時報價與下單
