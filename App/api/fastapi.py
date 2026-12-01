from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.params import Query, Depends
import uvicorn
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from typing import Annotated

from repositories.ticker import TickerRepository
from validation.config import Config

from api.dependencies import get_ticker_repo
from api.schemas.schemas import UtcDatetime, PaginatedResponse, TickerResponse


class Api:
    def __init__(
            self,
            config: Config,
    ):
        self.config = config
        self.engine = create_async_engine(config.database_dsn)
        self.session_factory = async_sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
        )

        self.router = APIRouter(prefix="/api/tickers", tags=["tickers"])
        self._register_routes()
        self.app = self._create_app()

    def run(self):
        uvicorn.run(self.app, host=self.config.api_host, port=self.config.api_port)

    def _create_app(self) -> FastAPI:
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            app.state.session_factory = self.session_factory
            yield
            await self.engine.dispose()

        app = FastAPI(title="Deribit Tracker API", lifespan=lifespan)
        app.include_router(self.router)
        return app

    def _register_routes(self):
        @self.router.get("", response_model=PaginatedResponse[TickerResponse])
        async def tickers(
                ticker: Annotated[str, Query(min_length=1)],
                date_from: Annotated[
                    UtcDatetime | None, Query(description="Начало периода (ISO 8601 или Unix timestamp)")] = None,
                date_to: Annotated[
                    UtcDatetime | None, Query(description="Конец периода (ISO 8601 или Unix timestamp)")] = None,
                page: Annotated[int, Query(ge=1, description="Номер страницы")] = 1,
                size: Annotated[int, Query(ge=1, le=500, description="Записей на странице")] = 50,
                repo: TickerRepository = Depends(get_ticker_repo),
        ):
            if date_from and date_to and date_from > date_to:
                raise HTTPException(status_code=422, detail="date_from must be <= date_to")

            items, total = await repo.get_tickers(
                name=ticker,
                date_from=date_from,
                date_to=date_to,
                page=page,
                size=size,
            )
            return PaginatedResponse(items=items, total=total, page=page, size=size)

        @self.router.get("/last", response_model=TickerResponse)
        async def last(
                ticker: Annotated[str, Query(min_length=1)],
                repo: TickerRepository = Depends(get_ticker_repo),
        ):
            ticker = await repo.get_latest(ticker)

            if ticker is None:
                raise HTTPException(status_code=404)

            return ticker