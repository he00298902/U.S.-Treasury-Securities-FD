# Phase 1 — Toy Test

最小可跑版本：FastAPI + Vite/React，預設用 mock 資料，不需要 FRED API key 就能驗收完整 UI/UX/API 串接。

```
toy_test_phase_1/
├─ backend/   FastAPI · 2 endpoints + /health · pytest smoke
└─ frontend/  Vite + React + Recharts · 2 charts + health badge + refresh + error banner
```

---

## Endpoints

| Method | Path | 說明 |
|--------|------|------|
| GET | `/health` | `{status,mode}`；mode = `mock` 或 `real` |
| GET | `/api/yields/curve` | UST 殖利率曲線快照 |
| GET | `/api/inflation?years=5` | CPI / Core CPI YoY 時序 |

---

## 1. Backend — 跑起來 & API 驗收

```powershell
cd "E:\U.S.-Treasury-Securities-FD\toy_test_phase_1\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 可選：建立 .env（預設不建也能跑，會用 mock）
copy .env.example .env

uvicorn app.main:app --reload --port 8000
```

### ✅ API 驗收

**自動化（pytest smoke）：**
```powershell
pytest -v
```
應看到 4 個綠勾：`test_health`、`test_yields_curve_shape`、`test_inflation_default_years`、`test_inflation_param_validation`。

**手動（Swagger UI）：**
- 開 http://localhost:8000/docs
- 點 `/api/yields/curve` → Try it out → Execute → 回傳 11 筆 JSON
- 點 `/api/inflation` → 換不同 `years` 值 → 看回傳筆數 = `years * 12`
- 點 `/api/inflation` 傳 `years=0` → 422（pydantic 驗證）

---

## 2. Frontend — UI/UX 驗收

```powershell
cd "E:\U.S.-Treasury-Securities-FD\toy_test_phase_1\frontend"
npm install
npm run dev
```

開 http://localhost:5173

### ✅ UI 驗收 checklist

- [ ] 看到標題「FDASH — Phase 1 toy test」
- [ ] 標題旁綠燈 + 「ok · mock」（real 模式時會顯示「ok · real」）
- [ ] 看到「Yield curve (latest)」折線圖（X：1M~30Y，Y：殖利率 %）
- [ ] 看到「CPI vs Core CPI」雙線圖（橘=CPI，紫=Core）
- [ ] 滑鼠移到圖上有 tooltip 顯示數值

### ✅ UX 驗收 checklist

- [ ] **Loading state**：頁面剛開的瞬間，圖區顯示「Loading…」灰字
- [ ] **Refresh 鈕**：點右上 Refresh → 圖區短暫變「Loading…」→ 重新填上
- [ ] **Error state**：把 backend 用 Ctrl+C 關掉 → 點 Refresh → 出現紅色 banner「Backend unreachable: …」、健康燈變紅、圖區顯示「No data」
- [ ] **Recovery**：把 backend 重啟 → 點 Refresh → 紅 banner 消失、圖回來

---

## 3. 切換到真實 FRED 資料

1. 到 https://fred.stlouisfed.org/docs/api/api_key.html 申請免費 API key
2. 編輯 `backend/.env`：
   ```
   USE_REAL_DATA=1
   FRED_API_KEY=你的key
   ```
3. 重啟 `uvicorn`
4. 重整前端 → 健康燈右邊文字變「ok · real」，兩張圖換成真資料
5. `pytest -v` 仍應全綠（測試只驗 schema 不驗具體數值）

> ⚠️ Real 模式下若 FRED 回錯（key 無效、網路斷），API 回 502，前端會顯示 error banner — 這也是 UX 驗收的一部分。

---

## 與正式 Phase 1 的差異

| 項目 | Toy test (本目錄) | 正式 Phase 1 (`backend/`、`frontend/`) |
|------|----|----|
| Endpoints | 2 個（yields/curve、inflation） | 7 個（含 spread、breakeven、fed corridor、credit） |
| 資料源 | mock 預設 + FRED 可選 | FRED + yfinance |
| 快取層 | 無 | parquet (`tmp_data/`) |
| 前端圖數 | 2 | 5 |
| 用途 | 驗串接 & UI/UX skeleton | 完整功能 |
