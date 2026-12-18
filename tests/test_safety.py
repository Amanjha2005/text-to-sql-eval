import sqlite3

import pytest

from src.safety import UnsafeSQL, check_sql, safe_run_sql


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.sqlite"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE people (id INTEGER, name TEXT)")
    con.executemany("INSERT INTO people VALUES (?, ?)", [(i, f"p{i}") for i in range(2500)])
    con.commit()
    con.close()
    return str(path)


@pytest.mark.parametrize("sql", [
    "SELECT * FROM people",
    "select count(*) from people;",
    "WITH t AS (SELECT 1) SELECT * FROM t",
    "SELECT name FROM people WHERE name = 'update'",
    "SELECT 'a;b' FROM people",
    "SELECT * FROM people -- drop table people",
])
def test_allowed(sql):
    assert check_sql(sql) is True


@pytest.mark.parametrize("sql", [
    "DROP TABLE people",
    "DELETE FROM people",
    "INSERT INTO people VALUES (1, 'x')",
    "UPDATE people SET name = 'x'",
    "SELECT 1; DROP TABLE people",
    "PRAGMA table_info(people)",
    "ATTACH DATABASE 'x.db' AS x",
    "CREATE TABLE t (a int)",
    "",
    "   ",
    "/* hide */ DELETE FROM people",
])
def test_blocked(sql):
    with pytest.raises(UnsafeSQL):
        check_sql(sql)


def test_row_limit(db):
    assert len(safe_run_sql(db, "SELECT * FROM people")) == 1000
    assert len(safe_run_sql(db, "SELECT * FROM people", max_rows=5)) == 5


def test_runs_select(db):
    assert safe_run_sql(db, "SELECT count(*) FROM people") == [(2500,)]


def test_database_is_read_only(db):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("DELETE FROM people")
    con.close()