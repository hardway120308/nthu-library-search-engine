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

Detail parser 會將 detail page 欄位映射到下列書目欄位：

`title`、`authors`、`isbn`、`publisher`、`publish_year`、`language`、
`keywords`、`subjects`、`description`、`edition`、`cover_url` 與
`availability`。`authors`、`publishers`、`keywords`、`subjects` 會被
normalizer 轉成去重後的字串陣列，方便寫入關聯表。

出版年份與版本會在 normalizer 階段轉成整數；例如 `2015.` 會變成
`2015`，`初版` 會變成 `1`。Primo 目前的 detail DOM 通常提供
`subject`，不一定提供獨立的 `keyword` 欄位，因此沒有來源時
`keywords` 會是空陣列，不會將主題資料重複冒充關鍵字。

封面目前保存 `cover_url`（例如 Primo/Syndetics 的圖片 URL）。建議資料庫
先保存 URL；若日後需要本地快取，再新增 media table 或下載目錄，避免把
圖檔 BLOB 和書目欄位綁在一起。

欄位解析順序是：

1. Primo 的 `data-details-label` row（例如 `creator`、`subject`、`identifier`）、
   `data-field-name`、`itemprop` 與 label/value DOM。
2. Primo metadata component。
3. `application/ld+json` 結構化資料。

若 detail page 缺少某個欄位，synchronizer 會保留搜尋結果頁已取得的值，
不會用空值覆蓋它。

館藏資料會從 `prm-location-items` 解析，輸出 `location`、`status`、
`call_number` 與原始 `text`；Primo 將部分館藏內容以單行文字呈現時，
parser 也會使用「館藏地/館藏狀態」、「目前可獲得」及「索書號」標籤
進行 fallback 解析。