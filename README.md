# NTHU Library Search Engine

## 安裝

```bash
uv sync
```

首次使用前，先建立 NTHU 登入狀態：

```bash
uv run python -m scraper.auth
```

請在開啟的瀏覽器中完成登入，回到終端機按 Enter。登入狀態預設儲存於：

```text
.auth/nthu-storage-state.json
```

請勿將此檔案提交或分享。登入狀態失效時，重新執行登入指令即可。

## 執行爬蟲

```bash
uv run nthu-library-search-engine crawl
```

預設值：

| 選項 | 預設值 | 說明 |
|---|---|---|
| `--output` | `data/book_ids.txt` | 儲存 book ID 的文字檔 |
| `--storage-state` | `.auth/nthu-storage-state.json` | Playwright 登入狀態 |
| `--log-level` | `INFO` | 終端機 log 等級 |
| `--headless` | 關閉 | 是否以無頭模式執行瀏覽器 |

程式會自動爬取所有可用頁面，直到沒有下一頁或沒有新的 book ID。
同一個 book ID 不會重複寫入輸出檔案。

### 指定輸出檔案

```bash
uv run nthu-library-search-engine crawl \
  --output data/my_book_ids.txt
```

### 指定登入狀態檔

```bash
uv run nthu-library-search-engine crawl \
  --storage-state /path/to/nthu-storage-state.json
```

### 使用無頭模式

確認登入狀態檔有效後，可以使用：

```bash
uv run nthu-library-search-engine crawl --headless
```

### 調整 log 顯示等級

可用等級為 `DEBUG`、`INFO`、`WARNING`、`ERROR`：

```bash
uv run nthu-library-search-engine crawl --log-level DEBUG
uv run nthu-library-search-engine crawl --log-level WARNING
```

### 中斷爬蟲

執行中按下 `Ctrl+C` 會關閉瀏覽器並結束程式。

如果爬蟲遇到 timeout，在最後一次 retry 前會暫停，讓使用者檢查或登入
已開啟的瀏覽器。完成後回到終端機按 Enter 繼續。

## 查看指令說明

```bash
uv run nthu-library-search-engine --help
uv run nthu-library-search-engine crawl --help
```
