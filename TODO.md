# TODO

- [ ] `backend/requirements.txt`：建立 Python 依賴清單，加入 `selenium`、`fastapi`、`uvicorn`、`pydantic`，並分開標示測試套件。
- [ ] `backend/database/schema.sql`、`backend/database/connection.py`：建立 SQLite schema、FTS5 table、connection 與 transaction 初始化流程。
- [ ] `backend/database/repository.py`：完成書目與同步紀錄的 CRUD、`source_id` Upsert、`raw_hash` 比對及統計查詢。
- [ ] `backend/crawler/client.py`：完成 Selenium WebDriver、headless 設定、AJAX 等待、分頁、詳細頁載入與 browser 關閉。
- [ ] `backend/crawler/parser.py`：使用 Selenium DOM API 解析書目欄位、館藏狀態、館藏位置與詳細頁連結。
- [ ] `backend/crawler/normalizer.py`、`backend/crawler/sync.py`：完成欄位清理、ISBN/年份格式化、hash 計算、錯誤處理與同步流程。
- [ ] `backend/cli.py`：完成 `crawl` 指令，建立 crawler/database dependencies 並將爬蟲資料寫入 SQLite。
- [ ] `backend/app/main.py`、`backend/app/routes.py`、`backend/app/schemas.py`：完成 FastAPI app、health/statistics/book API 與 response schema。
- [ ] `frontend/src/services/api.js`、`frontend/src/App.vue`、`frontend/src/components/`：完成搜尋 API 呼叫、搜尋表單、結果列表、載入狀態與分頁介面。
- [ ] `tests/fixtures/`、`tests/test_*.py`：建立 Selenium/parser fixture、database、sync、API 與 frontend 相關測試，確認無網路時仍可測試核心邏輯。
