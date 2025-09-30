import os, asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

url = os.environ["DATABASE_URL"]  # e.g. postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/petcare
engine = create_async_engine(url)

async def main():
    async with engine.connect() as conn:
        result = await conn.execute(text("select version()"))
        row = result.fetchone()  # no await
        print("Connected OK ->", row[0])

if __name__ == "__main__":
    asyncio.run(main())
