# Selenium scraper package

`LibraryClient` 負責瀏覽器生命週期與頁面載入，不負責解析 DOM 或寫入資料庫。
實際圖書館 OPAC 的 URL template 與 selector 應由呼叫端注入：

```python
from scraper.client import ClientSelectors, LibraryClient

client = LibraryClient(
    "https://nthu.primo.exlibrisgroup.com/discovery/search",
    search_url_template=(
        "{base_url}?query=any,contains,1&tab=Everything"
        "&search_scope=MyInst_and_CI_NoResearch"
        "&vid=886UST_NTHU:886UST_NTHU"
        "&mfacet=rtype,include,books,1"
        "&mfacet=lang,include,chi,1&mfacet=lang,include,eng,1"
        "&lang=zh-tw&offset={offset}"
    ),
    page_size=10,
    headless=True,
    selectors=ClientSelectors(
        results=("css selector", "#results"),
        result_rows=("css selector", "#results tbody tr"),
        detail=("css selector", "#book-detail"),
        loading=("css selector", "#loading"),
    ),
)

try:
    for rendered_page in client.iter_book_sources(max_pages=3):
        # 將 rendered_page 傳給 LibraryParser。
        ...
finally:
    client.close()
```

測試時可透過 `driver_factory` 注入 fake WebDriver，避免啟動真實瀏覽器。

## Interactive debug entrypoint

先執行單元測試：

```bash
uv run pytest tests/test_scraper.py -q
```

要實際開啟 NTHU Primo 並觀察 Selenium render 後的頁面：

```bash
uv run scraper-debug --headed --max-pages 1 --max-books 1 --dump-dir .debug
```

- 不加 `--headed` 時使用 headless Chrome。
- `--max-books` 控制只開啟幾筆詳細頁，避免一次抓取過多資料。
- 詳細頁 timeout 預設重試 1 次；可用 `--detail-retries 0` 關閉重試。
- 網路導航錯誤（例如 `ERR_CONNECTION_RESET`）預設重試 3 次，
  使用指數退避 2、4、8 秒；可用 `--navigation-retries` 和 `--retry-backoff` 調整。
- `--dump-dir` 會保存搜尋頁的 rendered HTML，可用 DevTools 或文字搜尋檢查 selector。
- 詳細頁資料會直接輸出成 JSON；單一本書登入、頁面載入或 selector 失敗時會跳過，
  並在 `--dump-dir` 保存 `detail-failed-<source_id>.html`，不會中止整批。