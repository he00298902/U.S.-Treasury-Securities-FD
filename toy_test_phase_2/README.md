# Phase 2 — Toy Test (ETL + DuckDB)

Phase 2 把 Phase 1 的「FastAPI 直連 fredapi」拆成兩件事：

1. **Dagster ETL** 排程把 FRED/yfinance 抓下來，按 `{source}/{series}/{year}.parquet` 落地
2. **FastAPI** 不再連外部 API；改用 **DuckDB** 直接 SQL 查 parquet

預設一樣不需要 FRED key — 用 mock fetcher 跑 ETL，或乾脆跳過 ETL 用 `seed.py` 直接灌假 parquet。

---

## 目錄

```
toy_test_phase_2/
├─ README.md                  ← 本檔
├─ .gitignore
├─ data/                      ← parquet 落地（gitignored）
│   └─ fred/{series}/{year}.parquet
├─ etl/                       ← Dagster 專案
│   ├─ pyproject.toml
│   ├─ fdash_etl/
│   │   ├─ config.py          ← 讀 DATA_DIR / USE_REAL_DATA / FRED_API_KEY
│   │   ├─ fetchers.py        ← mock / real FRED 切換
│   │   ├─ io.py              ← write_partitioned(...)
│   │   ├─ assets.py          ← yield_series_parquet, inflation_series_parquet
│   │   └─ definitions.py     ← Dagster Definitions + ScheduleDefinition
│   └─ tests/test_assets.py   ← materialize → 驗 parquet
├─ backend/                   ← FastAPI + DuckDB
│   ├─ requirements.txt
│   ├─ .env.example
│   └─ app/
│       ├─ config.py          ← 同樣 DATA_DIR
│       ├─ db.py              ← DuckDB SQL 查 parquet
│       ├─ seed.py            ← 跳過 Dagster 也能灌 parquet
│       ├─ main.py
│       └─ routers/
│           ├─ yields.py      ← SELECT latest per series
│           ├─ inflation.py   ← YoY computed by DuckDB window function
│           └─ etl.py         ← /api/etl/status
└─ frontend/                  ← 沿用 Phase 1 + EtlStatus 面板
    └─ src/components/EtlStatus.tsx
```

---

## Endpoints

| Method | Path | 來源 SQL |
|--------|------|---------|
| GET | `/health` | (含 data_dir / data_dir_exists) |
| GET | `/api/yields/curve` | `read_parquet('data/fred/DGS*/*.parquet')` + `QUALIFY ROW_NUMBER()` |
| GET | `/api/inflation?years=5` | `LAG(value, 12) OVER (ORDER BY date)` 算 YoY |
| GET | `/api/etl/status` | 掃 `data/` 下所有 parquet，回報 file/series/rows/last_modified |

---

## 操作計劃（三條跑道）

### 跑道 A — 跳過 Dagster，最快驗 backend + frontend

只需要 backend venv + seed 一次。

```powershell
cd "E:\U.S.-Treasury-Securities-FD\toy_test_phase_2\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 灌 parquet 假資料（不跑 Dagster）
python -m app.seed
# 應印出: seeded ~400 yield rows and 144 inflation rows under .../data

# 啟動 FastAPI
uvicorn app.main:app --reload --port 8000
```

驗收：
- http://localhost:8000/health → `data_dir_exists: true`
- http://localhost:8000/api/yields/curve → 11 筆
- http://localhost:8000/api/inflation → ≥36 筆（5y window，需要 12 個月暖機才有 YoY）
- http://localhost:8000/api/etl/status → 列 13 個檔
- `pytest -v` → 5 個綠勾（conftest 會在 temp dir 自動 seed）

### 跑道 B — 跑完整 Dagster ETL

```powershell
cd "E:\U.S.-Treasury-Securities-FD\toy_test_phase_2\etl"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]

# 啟動 Dagster UI
dagster dev
```

開 http://localhost:3000：
- Assets 頁 → 看到 `yield_series_parquet`、`inflation_series_parquet`
- 點 **Materialize all** → 跑完去看 `data/` 目錄
- Schedules 頁 → 看到 `daily_etl`（cron `0 16 * * 1-5`）

不開 UI，純 CLI：
```powershell
dagster asset materialize --select '*' -m fdash_etl.definitions
```

ETL pytest：
```powershell
pytest tests/ -v
```
→ `test_parquet_written`、`test_parquet_schema`、`test_yields_have_eleven_series` 三個綠勾。

### 跑道 C — 前端 UI/UX

```powershell
cd "E:\U.S.-Treasury-Securities-FD\toy_test_phase_2\frontend"
npm install
npm run dev
```
開 http://localhost:5173。

---

## ✅ 驗收 checklist

### API（pytest）
- [ ] `backend/`：`pytest -v` 5 個綠勾（health/yields/inflation/etl-status/422）
- [ ] `etl/`：`pytest tests/ -v` 3 個綠勾（materialize + schema + 11 series）

### API（Swagger 手動）
- [ ] http://localhost:8000/docs 看到 4 個端點，多了 `/api/etl/status`
- [ ] `/api/yields/curve` 回 11 筆，每筆 `tenor/years/yield`
- [ ] `/api/inflation?years=5` 回 ~60 筆，YoY 值在合理區間（~2%–7%）
- [ ] `/api/etl/status.files[*]` 包含 `source/series/file/rows/last_modified`

### UI
- [ ] 標題 **「FDASH — Phase 2 toy test」**，右側健康燈綠燈
- [ ] **ETL freshness 面板**：上方數字（Files / Total rows / Newest write），下方表格列每個 parquet
- [ ] 殖利率曲線圖（11 點）
- [ ] CPI / Core CPI 折線圖（5y）

### UX
- [ ] **Empty data**：刪掉 `data/` 整個資料夾 → 重整前端 → 圖顯示「No data」、紅 banner 跳出（503）→ `python -m app.seed` 後重整 → 恢復
- [ ] **Refresh 鈕**：點一下三個區塊一起 loading → 重新填上
- [ ] **健康燈警告色（橘）**：把 `.env` 的 `DATA_DIR` 指到不存在的路徑 → 重啟 backend → 健康燈變橘 + 「NO DATA DIR」

---

## Mock / Real 切換

`backend/.env`：
```
DATA_DIR=
USE_REAL_DATA=0
FRED_API_KEY=
```

切真實：
1. `DATA_DIR` 留空 → 預設 `toy_test_phase_2/data/`（建議）
2. `USE_REAL_DATA=1` + `FRED_API_KEY=你的key`
3. 在 **etl/** 跑 `dagster asset materialize --select '*' -m fdash_etl.definitions` → 寫真資料的 parquet
4. backend 端 **不需要重啟**（DuckDB 每次查都重讀 parquet）— 重整前端就更新
5. 健康燈右邊文字改成 `ok · real`

> `USE_REAL_DATA` 只影響 **ETL**。backend 任何時候都只是查 parquet，跟 mock/real 完全解耦。

---

## 與 Phase 1 toy 的差異

| 項目 | Phase 1 toy | Phase 2 toy |
|------|-------------|-------------|
| 資料來源 | FastAPI 直連 fredapi（or mock 函式） | Dagster ETL 寫 parquet，FastAPI 不碰外部 |
| 儲存 | 無 | `data/{source}/{series}/{year}.parquet` |
| 查詢層 | Python list comprehension | DuckDB SQL over parquet |
| YoY 計算 | Python 迴圈 | DuckDB `LAG(...) OVER (ORDER BY date)` |
| 新端點 | — | `/api/etl/status` |
| 排程 | 無 | Dagster `ScheduleDefinition` cron `0 16 * * 1-5` |
| 多裝的東西 | — | `dagster`、`dagster-webserver`、`duckdb` |

---

## 已知限制（toy 範圍）

- **不做 incremental load**：每次 materialize 都全量重寫。正式 Phase 2 會用 Dagster partitions（按日／按月）只寫增量。
- **不做 schema 驗證**：直接 `df.to_parquet`。正式版會用 pandera / pydantic 驗 schema。
- **DuckDB 連線**：每次 request 開新 in-memory connection。正式版會用 pooled persistent DuckDB 或 single-process catalog。
- **沒有 yfinance 端點**：MOVE / VIX 之類 Phase 1 README 列的 yfinance series 暫沒接（fetcher 留了介面但只示範 FRED）。
