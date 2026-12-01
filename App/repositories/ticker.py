from datetime import datetime
from typing import Any

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.ticker import Ticker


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

    async def get_history(
        self,
        name: str,
        date_from: datetime,
        date_to: datetime,
        limit: int = 500,
    ) -> list[Ticker]:
        stmt = (
            select(Ticker)
            .where(
                Ticker.name == name,
                Ticker.timestamp >= date_from,
                Ticker.timestamp <= date_to,
            )
            .order_by(Ticker.timestamp.desc())
            .limit(limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def delete_older_than(self, cutoff: datetime) -> int:
        stmt = delete(Ticker).where(Ticker.timestamp < cutoff)
        result = await self.session.execute(stmt)
        return result.rowcount or 0