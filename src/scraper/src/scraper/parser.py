"""Parser template for Selenium-rendered HTML responses."""


# TODO: from typing import Any, Dict, List
# TODO: from selenium.webdriver.common.by import By
# TODO: from selenium.webdriver.remote.webdriver import WebDriver
# TODO: from selenium.webdriver.remote.webelement import WebElement


class LibraryParser:
    # TODO: 定義搜尋結果、書目欄位與館藏資料的 CSS selector。
    # TODO: 定義 AJAX 載入後 DOM 的欄位對應規則。
    # TODO: Parser 使用 Selenium WebDriver/WebElement 讀取 rendered DOM。
    # TODO: Parser 只負責解析，不建立或關閉 WebDriver。

    def parse_search_results(self, rendered_page):
        # TODO: 使用 find_elements(By.CSS_SELECTOR, ...) 取得搜尋結果列。
        # TODO: 使用 WebElement.text 與 get_attribute() 解析 source_id。
        # TODO: 從搜尋結果解析每筆書目的 detail_url。
        # TODO: 不在 parser 中發出網路請求。
        raise NotImplementedError

    def parse_book_detail(self, rendered_page, source_id, detail_url):
        # TODO: 使用 find_element(By.CSS_SELECTOR, ...) 解析書名與書目欄位。
        # TODO: 使用 WebElement.text 讀取作者、ISBN 與出版資訊。
        # TODO: 使用 get_attribute("href") 取得封面與詳細頁網址。
        # TODO: 解析語言、主題與描述。
        # TODO: 將 source_id 與 detail_url 帶入原始書目資料。
        raise NotImplementedError

    def parse_availability(self, rendered_page):
        # TODO: 使用 find_elements(By.CSS_SELECTOR, ...) 取得館藏列。
        # TODO: 解析 AJAX 載入後的館藏狀態。
        # TODO: 解析館藏位置、索書號與可借閱資訊。
        # TODO: 沒有館藏資料時回傳空集合或明確的空值。
        raise NotImplementedError
