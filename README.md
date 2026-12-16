# 禾新物理治療所｜預約、班表與副產品管理系統

整合物理治療所日常營運流程的後台管理系統，涵蓋治療師班表排程、客戶看診預約防撞與改期、療程目錄管理，以及復健副產品庫存補貨、訂單處理與營收統計報表。

## 系統畫面預覽

![禾新物理治療所系統畫面](docs/demo.jpg)

## 核心功能

- **營運概覽儀表板**：即時統計已預約療程、已完成療程、待取貨訂單數與有效預估總營收。
- **預約管理與防撞**：支援建立、查詢、改期、取消及完成預約；建立與改期時自動檢查治療師排班時段與撞單衝突，取消後即時釋出時段。
- **治療師班表排程**：支援依日期與治療師篩選可預約時段、建立新班表，以及點擊班表卡片一鍵帶入預約或完成改期。
- **復健副產品與庫存管理**：提供商品瀏覽、「選購」自動扣減庫存、「補貨」輸入正整數直接累加庫存、低庫存警示，以及訂單取貨／取消自動回補庫存。
- **訂單紀錄匯出**：支援一鍵匯出含 UTF-8 BOM 的副產品訂單 CSV 報表，方便對帳與彙整。

## 技術架構

- **Backend**：Python 3.10+、FastAPI、Pydantic
- **Database**：SQLite、遞增 SQL Migration
- **Frontend**：HTML5、CSS3、Vanilla JavaScript（三層架構 `routes` → `facade` → `repository`）
- **Tests**：pytest、FastAPI TestClient

## 專案結構

```text
.
├── docs/             # 系統規格、開發紀錄、藍圖與展示截圖 (demo.jpg)
├── migrations/       # SQLite schema 與初始治療師／療程／商品目錄資料
├── scripts/          # 展示用初始預約與訂單資料腳本
├── src/
│   ├── routes.py     # HTTP API 端點與靜態頁面路由
│   ├── facade.py     # 業務規則、排班／防撞檢查與狀態流轉
│   ├── repository.py # SQLite 資料存取與交易操作
│   ├── db.py         # 資料庫連線管理
│   ├── migrate.py    # 遞增 Migration 執行器
│   └── errors.py     # 統一業務與 HTTP 錯誤定義
├── test/             # pytest 自動化測試
├── ui/               # HTML / CSS / JavaScript 前端介面
├── requirements.txt
└── README.md
```

## 本機執行（Windows / CMD）

系統需求：**Python 3.10** 或更新版本。

### 1. 下載專案並進入目錄

```cmd
git clone https://github.com/tml1122-ctrl/physical-therapy-clinic-system.git
cd physical-therapy-clinic-system
```

### 2. 建立並啟動虛擬環境

```cmd
python -m venv .venv
.venv\Scripts\activate
```

> 若使用 macOS / Linux，啟動指令為：`source .venv/bin/activate`

### 3. 安裝相依套件並初始化展示資料

```cmd
pip install -r requirements.txt
python scripts/seed_demo.py
```

### 4. 啟動服務

```cmd
uvicorn src.routes:app --host 127.0.0.1 --port 8000
```

啟動完成後，打開瀏覽器前往 `http://127.0.0.1:8000` 即可開始操作。

- 首次啟動時會依 `migrations/` 自動建立本機 SQLite 資料庫（`data/gear.db`）。
- `scripts/seed_demo.py` 會匯入預設的展示預約與副產品訂單；該腳本支援重複執行，不會重複建立相同紀錄。

## 執行自動化測試

在已啟動虛擬環境的終端機中執行：

```cmd
pytest -v
```

## 資料與環境說明

- 本機 SQLite 資料庫檔案不納入 Git 版本控管，每次於新環境啟動時皆由 `migrations/` 自動建置乾淨結構。
- 內建的治療師、療程項目、副產品與展示客戶資料均為系統展示預設值。
