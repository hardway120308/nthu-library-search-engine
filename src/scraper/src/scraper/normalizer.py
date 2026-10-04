"""Book record normalization template."""


# TODO: import hashlib
# TODO: import json
# TODO: import re
# TODO: import unicodedata


class BookNormalizer:
    # TODO: 定義 parser raw record 到 books table 的欄位對映。
    # TODO: 定義文字、ISBN、年份、作者與館藏欄位的正規化規則。

    def normalize(self, raw_book):
        # TODO: 正規化每個書目欄位並建立 database record。
        # TODO: 清除 Selenium 擷取文字中的空白與隱藏字元。
        # TODO: 正規化 ISBN、出版年份、作者、主題與館藏資料。
        # TODO: 將空字串與無效值轉換成 None。
        # TODO: 驗證必要欄位 source_id、title 與 detail_url。
        # TODO: 計算 normalized record 的 raw_hash。
        raise NotImplementedError

    def normalize_text(self, value):
        # TODO: 移除 HTML/DOM 文字中的多餘空白與換行。
        # TODO: 統一全形/半形空白與常見分隔符號。
        raise NotImplementedError

    def normalize_isbn(self, value):
        # TODO: 移除 ISBN 的連字號與空白。
        # TODO: 驗證 ISBN-10 或 ISBN-13 的基本格式。
        raise NotImplementedError

    def normalize_publish_year(self, value):
        # TODO: 從出版資訊文字中抽取四位數年份。
        # TODO: 無法解析時回傳 None。
        raise NotImplementedError

    def normalize_authors(self, value):
        # TODO: 將作者列表轉成穩定且可儲存的格式。
        # TODO: 統一作者之間的分隔符號。
        raise NotImplementedError

    def calculate_raw_hash(self, normalized_book):
        # TODO: 依固定欄位順序序列化 normalized book。
        # TODO: 計算穩定 hash，供 repository 判斷內容是否變更。
        raise NotImplementedError
