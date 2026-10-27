from database.connection import DatabaseConnection

def test_db_context_manager():
    with DatabaseConnection() as conn:
        assert conn.raw_conn is not None

    assert conn.raw_conn is None

