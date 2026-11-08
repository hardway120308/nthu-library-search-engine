-- TODO: 建立 books 資料表。
-- TODO: 加入 id、source_id、isbn、title、subtitle、authors。
-- TODO: 加入 publisher、publish_year、language、subjects、description。
-- TODO: 加入 cover_url、detail_url、availability、location、call_number。
-- TODO: 加入 raw_hash、first_seen_at、last_seen_at 與 is_active。
-- TODO: 對 source_id 建立 UNIQUE constraint。
-- TODO: 建立 ISBN、title 與 last_seen_at 索引。
-- TODO: 將 title、authors、publisher、subjects、description 加入全文搜尋。
-- TODO: 建立 crawl_runs，記錄每次同步的時間、狀態與統計。

CREATE TABLE IF NOT EXISTS publishers(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS authors(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS books(
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    cover TEXT UNIQUE,
    publish_year INTEGER NOT NULL,
    summary TEXT,
    language TEXT NOT NULL,
    isbn TEXT NOT NULL UNIQUE,
    publisher_id INTEGER,
    FOREIGN KEY(publisher_id) REFERENCES publishers(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS book_authors(
    book_id INTEGER NOT NULL,
    author_id INTEGER NOT NULL,
    PRIMARY KEY(book_id, author_id),
    FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY(author_id) REFERENCES authors(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS subjects(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS book_subjects(
    book_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    PRIMARY KEY(book_id, subject_id),
    FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY(subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_books_source_id ON books(source_id);

