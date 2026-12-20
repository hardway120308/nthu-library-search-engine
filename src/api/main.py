"""FastAPI application entry point template."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import dotenv
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import create_router
from api.search_state import SearchServiceCache
from database.connection import DatabaseConnection
from database.repository import BookRepository
from search.tokenizer import Tokenizer
from search.tokenizer.map_loader import MapLoader


def create_app(
    database_path: str | Path = "data/library.db",
    tokenizer: Tokenizer | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        search_tokenizer = tokenizer
        if search_tokenizer is None:
            vocabulary = MapLoader("data/tokenizer/cassotis_tc.txt")
            search_tokenizer = Tokenizer(vocabulary.mp, vocabulary.max_length)

        database = DatabaseConnection(database_path)
        search_service_cache = SearchServiceCache(
            BookRepository(database),
            search_tokenizer,
            database.database_path,
        )
        app.state.search_service_cache = search_service_cache
        try:
            yield
        finally:
            search_service_cache.close()

    app = FastAPI(lifespan=lifespan)
    app.include_router(create_router())
    app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5500"])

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
