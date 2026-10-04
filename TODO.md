# TODO

- [ ] `pyproject.toml` 與五個 package 的 `pyproject.toml`：完成 uv workspace dependencies 與開發指令設定。
- [ ] `src/database/src/database/schema.sql`、`connection.py`：建立 SQLite schema、connection 與 transaction 初始化流程。
- [ ] `src/database/src/database/repository.py`：完成書目與同步紀錄的 CRUD、`source_id` Upsert、`raw_hash` 比對及統計查詢。
- [ ] `src/scraper/src/scraper/client.py`：完成 Selenium WebDriver、headless 設定、AJAX 等待、分頁、詳細頁載入與 browser 關閉。
- [ ] `src/scraper/src/scraper/parser.py`：使用 Selenium DOM API 解析書目欄位、館藏狀態、館藏位置與詳細頁連結。
- [ ] `src/scraper/src/scraper/normalizer.py`、`sync.py`：完成欄位清理、ISBN/年份格式化、hash 計算、錯誤處理與同步流程。
- [ ] `src/cli/src/cli/main.py`：完成 `crawl` 與 `api` 指令，建立跨 package dependencies。
- [ ] `src/api/src/api/main.py`、`routes.py`、`schemas.py`：完成 FastAPI app、health/statistics/book API 與 response schema。
- [ ] `src/search/src/search/service.py`：完成書目搜尋服務與 SQLite FTS5 查詢。
- [ ] `frontend/src/services/api.js`、`frontend/src/App.vue`、`frontend/src/components/`：完成搜尋 API 呼叫、搜尋表單、結果列表、載入狀態與分頁介面。
- [ ] `tests/fixtures/`、`tests/test_*.py`：建立 Selenium/parser fixture、database、sync、API 與 frontend 相關測試，確認無網路時仍可測試核心邏輯。
