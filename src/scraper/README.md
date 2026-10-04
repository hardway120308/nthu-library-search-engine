# Selenium scraper package

`LibraryClient` 負責瀏覽器生命週期與頁面載入，不負責解析 DOM 或寫入資料庫。
實際圖書館 OPAC 的 URL template 與 selector 應由呼叫端注入：

```python
from scraper.client import ClientSelectors, LibraryClient

client = LibraryClient(
    "https://library.example/opac",
    search_url_template="{base_url}/search?query=python&page={page}",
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