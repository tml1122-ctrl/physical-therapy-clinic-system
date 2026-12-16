# 禾新物理治療所｜預約、班表與副產品管理系統

課堂專題原型，示範物理治療所的預約排程、治療師班表，以及復健副產品訂單與庫存管理流程。**本專案為教學／展示用途，並非可直接投入營運的醫療資訊系統。**

## 功能

- **預約管理**：建立、查詢、改期、取消及完成預約；檢查治療師時段衝突。
- **治療師班表**：新增與篩選可預約時段，從班表卡片帶入預約表單。
- **副產品與訂單**：商品瀏覽、下單扣庫存、補貨、取貨、取消訂單時回補庫存。
- **營運概覽**：顯示預約、完成療程、待取貨訂單及預估營收統計。
- **CSV 匯出**：匯出副產品訂單紀錄。

## 技術

- Backend: Python, FastAPI, Pydantic
- Database: SQLite, SQL migration
- Frontend: HTML, CSS, JavaScript
- Tests: pytest, FastAPI TestClient

## 專案結構

```text
.
├── migrations/       # SQLite schema 與初始目錄資料
├── scripts/          # Demo 資料初始化
├── src/
│   ├── routes.py     # HTTP API 與靜態頁面路由
│   ├── facade.py     # 業務規則與狀態流程
│   ├── repository.py # SQL 與資料存取
│   ├── db.py
│   ├── migrate.py
│   └── errors.py
├── test/             # pytest 測試
├── ui/               # HTML/CSS/JavaScript 前端
├── requirements.txt
└── README.md
```

## 本機執行

需要 Python 3.10 或更新版本。

```bash
git clone https://github.com/<你的 GitHub 帳號>/physical-therapy-clinic-system.git
cd physical-therapy-clinic-system

python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python scripts/seed_demo.py
uvicorn src.routes:app --host 127.0.0.1 --port 8000
```

開啟 http://127.0.0.1:8000

第一次啟動時會依 `migrations/` 自動建立 `data/gear.db`。`scripts/seed_demo.py` 會加入虛構展示預約與訂單；可重複執行，不會重複新增相同展示紀錄。

## 執行測試

```bash
pytest -v
```

## Google Colab Demo

本專案附有 `colab_demo.ipynb`，可在 Colab 依序執行：
1. Clone GitHub repository
2. 安裝 Python dependencies
3. 安裝 Cloudflare Tunnel
4. 初始化展示資料
5. 啟動 FastAPI 並建立 Quick Tunnel 公開網址

Quick Tunnel 是臨時展示網址，Runtime 結束後即失效。請勿在公開 Tunnel 上放置真實個資或用於正式服務。

## 資料與隱私

- SQLite 資料庫不納入 Git；每次新環境由 migration 建立。
- 初始治療師、療程與商品均為虛構展示資料。
- Demo 客戶使用虛構姓名及保留作展示用途的電話字串，不代表真實個案。
- 不要提交 `.env`、API 金鑰、真實客戶資料或正式資料庫。

## 限制

此版本是課堂原型，尚未實作登入與角色權限、個資保護機制、完整稽核紀錄、正式部署設定及多使用者併發控制。請勿用於真實病患資料或正式營運。

## 開發背景

本專案由課堂「AI 協作程式設計」作業發展而來，功能與程式碼經過人工調整及測試。公開版本保留專案原有的分層設計與主要操作流程。
