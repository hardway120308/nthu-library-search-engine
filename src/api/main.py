"""FastAPI application entry point template."""


import os

import dotenv
import uvicorn
from fastapi import FastAPI, APIRouter

# TODO: from database.connection import DatabaseConnection
# TODO: from database.repository import BookRepository
# TODO: from api.routes import create_router


# TODO: 建立 FastAPI application factory。
# TODO: 註冊 database、search 與 API route dependencies。

api_router = APIRouter()

def create_app():
    app = FastAPI()
    app.include_router(api_router)
    # TODO: 建立並設定 FastAPI application。
    # TODO: 搜尋功能尚未實作時，先保留 health 或基本狀態 endpoint。


def run_server(host: str, port: int, reload: bool):
    # TODO: 使用 uvicorn 啟動 create_app() 產生的 FastAPI application。
    # TODO: 將 host、port 與 reload 選項傳給 API server。
    uvicorn.run("main:app", host= host, port= port, reload= reload)


def main():
    dotenv.load_dotenv(".env")
    # TODO: 作為 api console entrypoint。
    # TODO: 解析 host、port 與 reload 設定。
    # TODO: 呼叫 run_server() 啟動 FastAPI backend。
    host = os.getenv("HOST")
    port = int(os.getenv("PORT"))
    reload = (os.getenv("RELOAD") == "True")
    run_server(host, port, reload)

if __name__ == "__main__":
    main()
