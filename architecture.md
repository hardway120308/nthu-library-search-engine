# NTHU Library Search Engine Architecture

## 1. 目標與範圍

- Python backend 負責爬蟲、資料清理、SQLite 儲存與搜尋 API。
- Node.js + Vue frontend 負責搜尋介面、結果呈現與後端 API 呼叫。
- 第一版先不處理搜尋功能（或者先使用sqlite FTS5）

```mermaid
flowchart LR
    A[圖書館API、資料] --> B[Python Crawler]
    B --> C[Parser]
    C --> D[Normalizer]
    D --> E[SQLite Repository]
    E --> F[搜尋API]
    F --> G[Python FastAPI]
    G --> H[Vue Frontend]
```

## 2. 技術選擇

### Backend

| 類別               | Library / Module       |                            用途 |
| ------------------ | ---------------------- | ------------------------------: |
| Runtime            | Python 3.11+           |                  執行爬蟲與 API |
| HTTP               | `requests`             | 只有直接呼叫圖書館 API 時才需要 |
| Browser automation | `selenium`             |  模擬瀏覽器並等待 AJAX 內容載入 |
| CLI parser         | Python 內建 `argparse` |  解析 `crawl` 與 `api` 指令參數 |
| Logging            | Python 內建 `logging`  |         記錄爬蟲與 API 啟動資訊 |
| File/path          | Python 內建 `pathlib`  |      處理 database 與設定檔路徑 |
| Process            | Python 內建 `sys`      |              回傳 CLI exit code |
| Web API            | `fastapi`              |              提供搜尋與統計 API |
| API server         | `uvicorn[standard]`    |                    啟動 FastAPI |
| Validation         | `pydantic`             |    定義 request/response schema |
| Database           | Python 內建 `sqlite3`  |       SQLite 連線與 transaction |
| Testing            | `pytest`               |                  單元與整合測試 |
| HTTP testing       | `httpx`                |               測試 API endpoint |
| Linter/Formatter   | Ruff                   |        格式化、Coding Style工具 |
| CLI Output         | rich                   |                     CLI輸出相關 |
| Setting            | python-dotenv          |                        讀取設定 |

### Frontend

| 類別              | Library / Module  |                            用途 |
| ----------------- | ----------------- | ------------------------------: |
| Runtime           | Node.js 20+       |                  執行前端工具鏈 |      
| Framework         | `vue`             |                  建立元件與頁面 |      
| Build tool        | `vite`            | 開發 server 與 production build |      
| Testing           | `vitest`          |          Vue 與 JavaScript 測試 |      
| Component testing | `@vue/test-utils` |             測試 Vue components |      
| Linting           | `eslint`          |         JavaScript/Vue 程式檢查 |      
| Formatting        | `prettier`        |         HTML、CSS、JS格式化工具 |      

## 3. 目錄架構

```text
backend/
  app/
    main.py                 # FastAPI application factory 與啟動入口
    routes.py               # TODO: HTTP route 定義
    schemas.py              # TODO: API request/response schema
  crawler/
    client.py               # LibraryClient：Selenium、等待、分頁
    parser.py               # LibraryParser：rendered HTML 解析
    normalizer.py           # BookNormalizer：欄位清理與 hash
    sync.py                 # CrawlSynchronizer：爬蟲結果同步資料庫
  database/
    connection.py           # DatabaseConnection：連線與 transaction
    schema.sql              # SQLite tables、indexes
    repository.py            # BookRepository：CRUD、Upsert、統計
  search/
    service.py              # BookSearchService：搜尋與分頁
  cli.py                    # CLI：crawl 與 api 兩個指令
  requirements.txt          # Python dependencies

data/
  library.db                # 本機 SQLite database

frontend/
  package.json              # Node dependencies 與 scripts
  vite.config.js            # Vite 設定與 backend proxy
  src/
    main.js                 # Vue application entry point
    App.vue                 # 頁面狀態與主要版面
    services/
      api.js                # Python backend API client
    components/
      SearchBox.vue         # 搜尋輸入與搜尋模式
      BookList.vue          # 書目結果列表
      Pagination.vue        # TODO: 分頁控制
      SearchFilters.vue     # TODO: 作者、ISBN、主題篩選

tests/
  fixtures/                 # 固定 HTML/JSON fixture
  test_parser.py            # parser 與 normalizer 測試
  test_database.py          # SQLite repository 測試
  test_search.py            # 搜尋服務測試
  test_api.py               # TODO: HTTP API 測試
```

## 4. Backend CLI

Backend CLI 只提供兩個指令，搜尋功能不在目前 CLI 範圍內。

```text
python -m backend.cli crawl --max-pages 10 --database data/library.db
python -m backend.cli api --host 127.0.0.1 --port 8000 --reload
```

### `crawl`

- 建立 Selenium WebDriver。
- 開啟圖書館 AJAX 搜尋頁與書目詳細頁。
- 解析 rendered DOM。
- 正規化書目欄位與計算 `raw_hash`。
- 透過 repository Upsert 至 SQLite。
- 記錄 crawl run 統計與錯誤。
- 結束時關閉 WebDriver。

### `api`

- 建立 FastAPI application。
- 註冊目前已完成的 backend routes。
- 由 Uvicorn 啟動 API server。
- `--host`、`--port` 與 `--reload` 由 CLI 傳入。

### CLI 所需套件與執行環境


