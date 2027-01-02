"""Each test gets its own private tables, so tests can't disturb the notebook's index."""
import os
import uuid

import pytest


@pytest.fixture
def db():
    psycopg = pytest.importorskip("psycopg")
    from ragops.db import URL
    from ragops.index import first_build, setup

    try:
        connection = psycopg.connect(URL, autocommit=True, connect_timeout=3)
    except psycopg.OperationalError:
        if os.environ.get("RAG_DB_REQUIRED"):          # set in GitHub Actions
            raise
        pytest.skip("the lab database is not running")
    schema = f"test_{uuid.uuid4().hex[:12]}"
    connection.execute("CREATE EXTENSION IF NOT EXISTS vector SCHEMA public")
    connection.execute(f"CREATE SCHEMA {schema}")
    connection.execute(f"SET search_path TO {schema}, public")
    setup(connection)
    first_build(connection)
    yield connection
    connection.execute(f"DROP SCHEMA {schema} CASCADE")
    connection.close()
