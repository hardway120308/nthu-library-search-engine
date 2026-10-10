"""Command-line entry point template for the workspace."""


# TODO: import argparse
# TODO: import logging
# TODO: import sys
# TODO: from pathlib import Path
# TODO: from api.main import run_server
# TODO: from database.connection import DatabaseConnection
# TODO: from database.repository import BookRepository
# TODO: from scraper.client import LibraryClient
# TODO: from scraper.normalizer import BookNormalizer
# TODO: from scraper.parser import LibraryParser
# TODO: from scraper.sync import CrawlSynchronizer


def build_argument_parser():
    # TODO: 建立 argparse.ArgumentParser。
    # TODO: 只註冊 crawl 與 api 兩個 subcommands。
    # TODO: 為 crawl 加入 --max-pages、--database 與 --headless 選項。
    # TODO: 為 api 加入 --host、--port 與 --reload 選項。
    raise NotImplementedError


def create_crawl_synchronizer(database_path, headless):
    # TODO: 建立 Selenium LibraryClient。
    # TODO: 建立 LibraryParser 與 BookNormalizer。
    # TODO: 建立 DatabaseConnection 與 BookRepository。
    # TODO: 將上述元件注入 CrawlSynchronizer。
    raise NotImplementedError


def run_crawl_command(arguments):
    # TODO: 讀取 crawl command 的 database、max-pages 與 browser 設定。
    # TODO: 建立 CrawlSynchronizer。
    # TODO: 啟動 Selenium，爬取書目並將資料 Upsert 至 SQLite。
    # TODO: 印出同步狀態、處理筆數、更新筆數與失敗筆數。
    # TODO: 發生錯誤時回傳非零 exit code。
    raise NotImplementedError


def run_api_command(arguments):
    # TODO: 讀取 api command 的 host、port 與 reload 設定。
    # TODO: 呼叫 api.main.run_server() 啟動 FastAPI backend。
    raise NotImplementedError


def main():
    # TODO: 解析 command-line arguments。
    # TODO: 當 command 是 crawl 時呼叫 run_crawl_command()。
    # TODO: 當 command 是 api 時呼叫 run_api_command()。
    # TODO: 沒有 command 或 command 不合法時顯示 help。
    raise NotImplementedError


if __name__ == "__main__":
    # TODO: 呼叫 main() 作為 CLI 入口。
    raise NotImplementedError
