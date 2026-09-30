"""Selenium client template for the AJAX library data source."""


# TODO: from typing import Iterator, Optional
# TODO: from selenium import webdriver
# TODO: from selenium.common.exceptions import TimeoutException, WebDriverException
# TODO: from selenium.webdriver.common.by import By
# TODO: from selenium.webdriver.support import expected_conditions as expected
# TODO: from selenium.webdriver.support.ui import WebDriverWait


class LibraryClient:
    # TODO: 保存圖書館 OPAC base URL 與搜尋 URL template。
    # TODO: 保存 Selenium WebDriver、browser options 與 driver factory。
    # TODO: 保存 page load timeout、explicit wait timeout 與請求間隔。
    # TODO: 保存搜尋結果與詳細頁使用的 CSS selector 或 locator 設定。

    def __init__(self, base_url, driver_factory=None):
        # TODO: 初始化 Selenium 設定，但不要在建構子中直接開始爬蟲。
        # TODO: 設定 headless、locale、User-Agent 與 browser options。
        # TODO: 注入 driver factory，方便測試時替換真實 WebDriver。
        raise NotImplementedError

    def start_driver(self):
        # TODO: 建立 Selenium WebDriver。
        # TODO: 設定 page load timeout 與 script timeout。
        raise NotImplementedError

    def wait_for_results(self):
        # TODO: 使用 WebDriverWait 等待 AJAX 搜尋結果容器出現。
        # TODO: 等待 loading indicator 消失或結果列完成載入。
        raise NotImplementedError

    def fetch_search_page(self, page_number):
        # TODO: 使用 driver 開啟指定搜尋結果分頁。
        # TODO: 等待 AJAX 完成後回傳 rendered page source 或 DOM snapshot。
        raise NotImplementedError

    def fetch_book_detail(self, detail_url):
        # TODO: 使用同一個 driver 開啟書目詳細頁。
        # TODO: 等待書目欄位與館藏資料載入完成。
        # TODO: 回傳 rendered page source 或可供 parser 使用的 DOM 資料。
        raise NotImplementedError

    def iter_book_sources(self, max_pages):
        # TODO: 逐頁呼叫 fetch_search_page。
        # TODO: 保留搜尋結果頁的 rendered content 供 parser 處理。
        # TODO: 遇到空結果或最後一頁時停止。
        raise NotImplementedError

    def close(self):
        # TODO: 關閉 WebDriver，釋放 browser process。
        raise NotImplementedError
