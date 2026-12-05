
import asyncio
import sys

from getpass import getpass
from psycopg.conninfo import make_conninfo
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


def get_database_connection():

    password = getpass("PostgreSQL password: ")

    return make_conninfo(
        host="localhost",
        port=5432,
        dbname="baladiya_checkpoints",
        user="baladiya_agent",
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
