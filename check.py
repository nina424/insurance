import asyncio
import os
from pathlib import Path

import asyncpg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / "agent-service" / ".env")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "insurance")
DB_USER = os.getenv("DB_USER", "insurance")
DB_PASSWORD = os.getenv("DB_PASSWORD")


async def main():
    if not DB_PASSWORD:
        raise SystemExit("DB_PASSWORD is not set in the environment or agent-service/.env")

    conn = await asyncpg.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )
    print("PG 版本:", await conn.fetchval("select version()"))
    print("表数量:", await conn.fetchval(
        "select count(*) from information_schema.tables where table_schema='public'"))
    print("产品数:", await conn.fetchval("select count(*) from products"))
    await conn.close()


asyncio.run(main())
