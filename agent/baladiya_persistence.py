import os

import asyncio
import sys

from getpass import getpass
from psycopg.conninfo import make_conninfo
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


def get_database_connection():

    password = os.getenv("BALADIYA_POSTGRES_PASSWORD")

    if not password:
        password = getpass("PostgreSQL password: ")

    return make_conninfo(
        host=os.getenv("BALADIYA_POSTGRES_HOST", "localhost"),
        port=int(os.getenv("BALADIYA_POSTGRES_PORT", "5432")),
        dbname=os.getenv("BALADIYA_POSTGRES_DB", "baladiya_checkpoints"),
        user=os.getenv("BALADIYA_POSTGRES_USER", "baladiya_agent"),
        password=password,
        connect_timeout=10
    )


async def initialize_database():

    connection_string = get_database_connection()

    async with AsyncPostgresSaver.from_conn_string(
        connection_string
    ) as checkpointer:

        await checkpointer.setup()

        print("PostgreSQL connection established")
        print("LangGraph checkpoint tables initialized")
        print("PostgreSQL checkpointer ready")


if __name__ == "__main__":

    if sys.platform == "win32":
        asyncio.run(
            initialize_database(),
            loop_factory=asyncio.SelectorEventLoop
        )
    else:
        asyncio.run(initialize_database())

# Baladiya-Trust - Technical responsibilities: Melek Ferjani, Mohamed Khalil Jbali
