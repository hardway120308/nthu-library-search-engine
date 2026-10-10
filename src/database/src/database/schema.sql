-- Database schema is not implemented yet.
-- TODO: 建立 books 資料表。
-- TODO: 加入 id、source_id、isbn、title、subtitle、authors。
-- TODO: 加入 publisher、publish_year、language、subjects、description。
-- TODO: 加入 cover_url、detail_url、availability、location、call_number。
-- TODO: 加入 raw_hash、first_seen_at、last_seen_at 與 is_active。
-- TODO: 對 source_id 建立 UNIQUE constraint。
-- TODO: 建立 ISBN、title 與 last_seen_at 索引。
-- TODO: 將 title、authors、publisher、subjects、description 加入全文搜尋。
-- TODO: 建立 crawl_runs，記錄每次同步的時間、狀態與統計。

CREATE TABLE IF NOT EXISTS books(
    source_id TEXT PRIMARY KEY,
    title TEXT,
    --cover url ???
    --authors ???
    --subjects ???
    publisher TEXT,
    publish_year INTEGER,
    edition INTEGER,
    isbn TEXT,
    language TEXT
)
