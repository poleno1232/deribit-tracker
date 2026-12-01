from datetime import datetime
from typing import Any

from models.ticker import Ticker
from sqlalchemy import delete, insert, select, func
from sqlalchemy.ext.asyncio import AsyncSession


class TickerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def bulk_add(self, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        await self.session.execute(insert(Ticker), items)

    async def get_latest(self, name: str) -> Ticker | None:
        stmt = (
            select(Ticker)
            .where(Ticker.name == name)
            .order_by(Ticker.timestamp.desc())
            .limit(1)
        )
        return await self.session.scalar(stmt)

    async def get_tickers(
        self,
        name: str,
        date_from: datetime,
        date_to: datetime,
        page: int = 1,
        size: int = 50,
    ) -> tuple[list[Ticker], int]:
        filters = [Ticker.name == name]

        if date_from is not None:
            filters.append(Ticker.timestamp >= date_from)
        if date_to is not None:
            filters.append(Ticker.timestamp <= date_to)

        count_stmt = select(func.count()).select_from(Ticker).where(*filters)
        total = await self.session.scalar(count_stmt) or 0

        if total == 0:
            return [], 0

        offset = (page - 1) * size
        stmt = (
            select(Ticker)
            .where(*filters)
            .order_by(Ticker.timestamp.desc())
            .offset(offset)
            .limit(size)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total
