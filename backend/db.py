"""Use exactly the project's existing .env/OPTIMARGIN_DSN settings."""
from contextlib import ExitStack
from fastapi import HTTPException
import logging
from scripts.db import connect

logger = logging.getLogger(__name__)

def unavailable(exc):
    # Never send credentials, DSN, SQL errors, or raw data to API clients.
    logger.error("Database request failed (%s)",type(exc).__name__)
    return HTTPException(503,"Database unavailable or query could not complete")

def get_reader():
    """One bounded read-only transaction per request; never mutate warehouse data."""
    with ExitStack() as stack:
        try:
            from psycopg.rows import dict_row
            conn=stack.enter_context(connect())
            conn.read_only=True
            cur=stack.enter_context(conn.cursor(row_factory=dict_row))
            cur.execute("SET LOCAL statement_timeout = '10s'")
        except Exception as exc:
            raise unavailable(exc) from None
        def read(sql,params=()):
            try:
                cur.execute(sql,params)
                return cur.fetchall()
            except Exception as exc:
                raise unavailable(exc) from None
        yield read
