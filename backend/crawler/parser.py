"""Parser template for Selenium-rendered HTML responses."""


class LibraryParser:
    # TODO: 定義搜尋結果、書目欄位與館藏資料的 CSS selector。
    # TODO: 定義 AJAX 載入後 DOM 的欄位對應規則。
    # TODO: Parser 只處理 rendered content，不建立 WebDriver。

    def parse_search_results(self, rendered_page):
        # TODO: 從 Selenium render 後的搜尋頁解析 source_id。
        # TODO: 從搜尋結果解析每筆書目的 detail_url。
        # TODO: 不在 parser 中發出網路請求。
        pass

    def parse_book_detail(self, rendered_page, source_id, detail_url):
        # TODO: 解析書名、副標題、作者、ISBN 與出版資訊。
        # TODO: 解析語言、主題、描述與封面網址。
        # TODO: 將 source_id 與 detail_url 帶入原始書目資料。
        pass

    def parse_availability(self, rendered_page):
        # TODO: 解析 AJAX 載入後的館藏狀態。
        # TODO: 解析館藏位置、索書號與可借閱資訊。
        # TODO: 沒有館藏資料時回傳空集合或明確的空值。
        pass
