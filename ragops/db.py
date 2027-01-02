"""Connects to the lab's PostgreSQL database, which has the pgvector extension."""
import os

import psycopg

URL = os.environ.get("RAG_DB", "postgresql://lab:lab@localhost:5433/lab")


def connect(url=None):
    """Each statement is saved at once, unless it is inside 'with db.transaction():'."""
    try:
        return psycopg.connect(url or URL, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as error:
        raise SystemExit("The lab database did not answer. Start Docker Desktop, then run: "
                         f"docker compose up -d --wait\n({str(error).strip().splitlines()[0]})") from None
