import asyncio
from datetime import datetime, timezone
from typing import Any

import aiohttp
from celery import Celery
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from validation.config import Config
from repositories.ticker import TickerRepository


def get_data(session_factory: async_sessionmaker[AsyncSession], currency: str):
    return asyncio.run(fetch_instruments(session_factory, currency))

async def fetch_instruments(session_factory: async_sessionmaker[AsyncSession], currency: str):
    items = await get_instruments(currency)

    async with session_factory() as session:
        repo = TickerRepository(session)
        await repo.bulk_add(items)
        await session.commit()

    return len(items)

async def get_instruments(currency: str) -> list[dict[str, Any]]:
    instruments_data = []

    async with aiohttp.ClientSession() as session:
        json = {
            "jsonrpc": "2.0",
            "id": 9344,
            "method": "public/get_book_summary_by_currency",
            "params": {
                "currency": currency,
                "kind": "future"
            }
        }
        async with session.post(
                "https://www.deribit.com/api/v2/public/get_book_summary_by_currency",
                json=json,
        ) as response:
            response.raise_for_status()
            data = await response.json()

    for item in data["result"]:
        instrument = item["instrument_name"]
        price = item.get("underlying_price") or item.get(
            "estimated_delivery_price"
        )

        ts_dt = datetime.fromtimestamp(
            float(item["creation_timestamp"]) / 1000.0,
            tz=timezone.utc,
        )

        instruments_data.append({
            "name": instrument,
            "price": float(price) if price is not None else None,
            "timestamp": ts_dt,
        })

    return instruments_data

class CeleryApp:
    def __init__(
            self,
            config: Config,
    ):
        self.engine = create_async_engine(config.database_dsn, poolclass=NullPool)
        self.session_factory = async_sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
        )

        self.app = Celery('checker', broker=config.rabbitmq_dsn)
        self.app.set_default()
        self._register_tasks()

        self.app.conf.beat_schedule = {
            "check-btc-every-minute": {
                "task": "checker.request_btc",
                "schedule": 60.0,
            },
            "check-eth-every-minute": {
                "task": "checker.request_eth",
                "schedule": 60.0,
            },
        }
        self.app.conf.timezone = "UTC"

    def start_worker(self):
        self.app.worker_main(argv=["worker", "--beat", "--loglevel=INFO"])

    def _register_tasks(self):
        @self.app.task(name="checker.request_btc")
        def request_btc_task():
            return get_data(self.session_factory, "BTC")

        @self.app.task(name="checker.request_eth")
        def request_eth_task():
            return get_data(self.session_factory, "ETH")