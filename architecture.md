# NTHU Library Search Engine Architecture

## 1. 目標與範圍

- CLI入口提供兩個功能：啓動爬蟲和啓動後端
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

| Library / Module       | 用途                            |
| :--------------------- | :------------------------------ |
| Python 3.11+           | 執行爬蟲與 API                  |
| `requests`             | 只有直接呼叫圖書館 API 時才需要 |
| `selenium`             | 模擬瀏覽器並等待 AJAX 內容載入  |
| Python 內建 `argparse` | 解析 `crawl` 與 `api` 指令參數  |
| Python 內建 `logging`  | 記錄爬蟲與 API 啟動資訊         |
| Python 內建 `pathlib`  | 處理 database 與設定檔路徑      |
| Python 內建 `sys`      | 回傳 CLI exit code              |
| `fastapi`              | 提供搜尋與統計 API              |
| `uvicorn[standard]`    | 啟動 FastAPI                    |
| `pydantic`             | 定義 request/response schema    |
| Python 內建 `sqlite3`  | SQLite 連線與 transaction       |
| `pytest`               | 單元與整合測試                  |
| `httpx`                | 測試 API endpoint               |
| Ruff                   | 格式化、Coding Style工具        |
| rich                   | CLI輸出                         |
| python-dotenv          | 讀取設定                        |

### Frontend

| Library / Module  | 用途                            |
| ----------------- | ------------------------------- |
| Node.js 20+       | 執行前端工具鏈                  |
| `vue`             | 建立元件與頁面                  |
| `vite`            | 開發 server 與 production build |
| `vitest`          | Vue 與 JavaScript 測試          |
| `@vue/test-utils` | 測試 Vue components             |
| `eslint`          | JavaScript/Vue 程式檢查         |
| `prettier`        | HTML、CSS、JS格式化工具         |

## 3. uv workspace 目錄架構

```text
pyproject.toml              # uv workspace root
src/scraper/
  pyproject.toml            # selenium dependency
  src/scraper/
    __init__.py
    client.py                # Selenium WebDriver 與 AJAX 等待
    parser.py                # rendered DOM 解析
    normalizer.py            # 欄位清理與 hash
    sync.py                  # 爬蟲結果同步資料庫
src/database/
  pyproject.toml            # SQLite package
  src/database/
    __init__.py
    connection.py            # SQLite connection 與 transaction
    repository.py            # CRUD、Upsert、統計
    schema.sql               # SQLite tables、indexes、FTS5
src/search/
  pyproject.toml            # database workspace dependency
  src/search/
    __init__.py
    service.py               # 書目搜尋與分頁
src/api/
  pyproject.toml            # FastAPI、Uvicorn 與 workspace dependencies
  src/api/
    __init__.py
    main.py                  # FastAPI application factory 與 server
    routes.py                # HTTP route 定義
    schemas.py               # Pydantic request/response schema
src/cli/
  pyproject.toml            # api、database、scraper workspace dependencies
  src/cli/
    __init__.py
    main.py                  # crawl 與 api CLI commands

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

## 4. Python import 與依賴檢查

各模組目前只保留 import TODO；實際撰寫時依下列邊界加入 imports：

| Module | 需要的 imports |
|---|---|
| `src/cli/src/cli/main.py` | `argparse`、`logging`、`sys`、`pathlib`，以及五個 workspace packages |
| `src/api/src/api/main.py` | `fastapi`、`uvicorn`、routes、database dependencies |
| `src/api/src/api/routes.py` | `fastapi`、API schemas、`search.service` |
| `src/api/src/api/schemas.py` | `pydantic`、`typing` |
| `src/scraper/src/scraper/client.py` | `selenium` 的 WebDriver、WebDriverWait、locator、exceptions，及 `typing` |
| `src/scraper/src/scraper/parser.py` | Selenium `WebDriver`、`WebElement`、`By`、`typing` |
| `src/scraper/src/scraper/normalizer.py` | Python 內建 `hashlib`、`json`、`re`、`unicodedata` |
| `src/scraper/src/scraper/sync.py` | `logging`、client、parser、normalizer、`database.repository` |
| `src/database/src/database/connection.py` | `sqlite3`、`contextlib`、`pathlib`、`typing` |
| `src/database/src/database/repository.py` | `sqlite3`、`datetime`、`database.connection` |
| `src/search/src/search/service.py` | `sqlite3`、`database.repository` |

### 必要的 production dependencies

```text
selenium
fastapi
uvicorn[standard]
pydantic
```

### 只在測試或特定情況使用

```text
pytest                 # Python unit/integration tests
httpx                  # FastAPI endpoint tests
requests               # 只有直接呼叫 API 時才需要
python-dotenv          # 只有使用 .env 設定時才需要
rich                   # 只改善 CLI 輸出，可延後
```

`argparse`、`logging`、`pathlib`、`sys`、`sqlite3`、`hashlib`、`json`、`re`、`unicodedata`、`contextlib`、`datetime` 與 `typing` 都是 Python 標準庫，不需要加入 requirements。

Parser 不需要 `beautifulsoup4`：直接使用 Selenium 的 `WebDriver`/`WebElement`、`find_element(s)`、`.text` 與 `get_attribute()` 讀取已完成 AJAX 的 DOM。Selenium 需要本機安裝 Chrome/Chromium 或 Firefox。Selenium 4.6 以上通常可使用 Selenium Manager 管理 driver，因此目前不新增 `webdriver-manager`。

## 5. 架構檢查結果

- CLI 入口與兩個指令已對應：`crawl` 負責 Selenium 到 SQLite，`api` 負責 FastAPI。
- `scraper` 的責任邊界正確：client 取頁面、parser 解析 DOM、normalizer 清理資料、sync 協調流程。
- `database` package 已有 connection、schema 與 repository 對應模組。
- `api` package 已有 `main.py`、`routes.py` 與 `schemas.py` 模板。
- `search` package 目前只保留介面與 import TODO，符合暫不實作搜尋的範圍。
- 前端仍透過 `frontend/src/services/api.js` 與後端 API 連接，未與爬蟲模組耦合。
- 舊 `backend/` 已移除；下一個必要工作是完成 uv lock、API route wiring 與 CLI dependency injection。
