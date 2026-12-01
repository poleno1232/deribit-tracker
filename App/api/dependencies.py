from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from repositories.ticker import TickerRepository


async def get_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


def get_ticker_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TickerRepository:
    return TickerRepository(session)


TickerRepoDep = Annotated[TickerRepository, Depends(get_ticker_repo)]