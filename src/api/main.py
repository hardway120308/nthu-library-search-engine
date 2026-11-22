"""FastAPI application entry point template."""

import os

import dotenv
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import create_router

# TODO: from database.connection import DatabaseConnection
# TODO: from database.repository import BookRepository


# TODO: 建立 FastAPI application factory。
# TODO: 註冊 database、search 與 API route dependencies。


def create_app():
    # TODO: 建立並設定 FastAPI application。
    # TODO: 搜尋功能尚未實作時，先保留 health 或基本狀態 endpoint。
    app = FastAPI()
    app.include_router(create_router())
    app.add_middleware(
        CORSMiddleware,
        allow_origins= ["http://127.0.0.1:5500"]
    )


    return app


def run_server(host: str, port: int, reload: bool):
    uvicorn.run("main:create_app", factory=True, host=host, port=port, reload=reload)


def main():
    dotenv.load_dotenv(".env")
    host = os.getenv("HOST")
    port = int(os.getenv("PORT"))
    reload = os.getenv("RELOAD") == "True"
    run_server(host, port, reload)


if __name__ == "__main__":
    main()
