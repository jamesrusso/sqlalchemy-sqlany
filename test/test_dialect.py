"""Tests for this dialect itself.

The first half needs no database. The second half creates and drops tables in
the scratch database named by SQLANY_TEST_URL, and is skipped without it.
"""

import os

import pytest
from sqlalchemy import (
    CheckConstraint, Column, ForeignKey, ForeignKeyConstraint, Index, Integer,
    MetaData, String, Table, UniqueConstraint, bindparam, case, create_engine,
    exc, insert, inspect, select, union_all,
)
from sqlalchemy.dialects import registry
from sqlalchemy.util import LRUCache

from sqlalchemy_sqlany.base import SQLAnyDialect

registry.register("sqlalchemy_sqlany", "sqlalchemy_sqlany.base", "SQLAnyDialect")

metadata = MetaData()
parent = Table(
    "sa_parent", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(20), nullable=False),
    Column("code", Integer),
    UniqueConstraint("code", name="uq_code"),
)
child = Table(
    "sa_child", metadata,
    Column("id", Integer, primary_key=True, autoincrement=False),
    Column("parent_id", ForeignKey("sa_parent.id", name="fk_by_id")),
    Column("parent_code", Integer),
    ForeignKeyConstraint(["parent_code"], ["sa_parent.code"], name="fk_by_code"),
    CheckConstraint("id >= 0", name="ck_id"),
    Index("ix_plain", "parent_id"),
    Index("ix_unique", "parent_id", "id", unique=True),
)


class CachingCompiler:
    """Compiles as Engine does: one cached string, reused with new values."""

    def __init__(self):
        self.dialect = SQLAnyDialect()
        self.dialect.paramstyle, self.dialect.positional = "qmark", True
        self.cache = LRUCache(100)

    def __call__(self, statement):
        compiled, extracted = statement._compile_w_cache(
            self.dialect, compiled_cache=self.cache, column_keys=[],
            for_executemany=False, schema_translate_map=None)[:2]
        params = compiled.construct_params(
            extracted_parameters=extracted, escape_names=False)
        expanded = compiled._process_parameters_for_postcompile(params)
        return " ".join(expanded.statement.split())


@pytest.fixture
def sql():
    return CachingCompiler()


@pytest.mark.parametrize("order", [(1, 5, 2), (5, 1, 2)])
def test_a_cached_limit_uses_its_own_value(sql, order):
    expected = {1: "SELECT FIRST ", 2: "SELECT TOP 2 ", 5: "SELECT TOP 5 "}
    for n in order:
        assert sql(select(parent.c.id).limit(n)).startswith(expected[n])
    assert len(sql.cache) == 1


def test_a_cached_offset_uses_its_own_value(sql):
    def text(limit, offset):
        return sql(select(parent.c.id).limit(limit).offset(offset)).split(" sa_")[0]

    assert text(3, 4) == "SELECT TOP 3 START AT 5"
    assert text(1, 9) == "SELECT TOP 1 START AT 10"
    assert text(3, 0) == "SELECT TOP 3"
    assert text(0, 2) == "SELECT TOP ALL START AT 3"
    assert text(0, 0) == "SELECT TOP ALL"
    assert len(sql.cache) == 1


def test_offset_without_limit(sql):
    assert sql(select(parent.c.id).offset(2)).startswith(
        "SELECT TOP ALL START AT 3 ")


def test_distinct_comes_before_the_limit(sql):
    assert sql(select(parent.c.name).distinct().limit(2)).startswith(
        "SELECT DISTINCT TOP 2 ")


def test_a_cached_order_by_uses_its_own_value(sql):
    def text(value):
        return sql(select(parent.c.id).order_by(
            case((parent.c.name == value, 0), else_=1))).split("ORDER BY ")[1]

    assert text("a") == "CASE WHEN (sa_parent.name = 'a') THEN 0 ELSE 1 END"
    assert text("b") == "CASE WHEN (sa_parent.name = 'b') THEN 0 ELSE 1 END"
    assert len(sql.cache) == 1


def test_limits_in_subqueries_stay_apart(sql):
    for inner, outer in ((1, 4), (6, 1)):
        sub = select(parent.c.id).limit(inner).subquery()
        text = sql(select(sub.c.id).limit(outer))
        words = {1: "FIRST", 4: "TOP 4", 6: "TOP 6"}
        assert text.startswith(f"SELECT {words[outer]} ")
        assert f"(SELECT {words[inner]} " in text


def test_literal_binds():
    text = str(select(parent.c.id).limit(1).offset(4).compile(
        dialect=SQLAnyDialect(), compile_kwargs={"literal_binds": True}))
    assert text.startswith("SELECT TOP 1 START AT 5 ")


def test_an_expression_as_limit_is_refused():
    with pytest.raises(exc.CompileError):
        select(parent.c.id).limit(bindparam("n")).compile(dialect=SQLAnyDialect())


def test_for_update_is_left_out(sql):
    assert "FOR UPDATE" not in sql(select(parent.c.id).with_for_update())


# --- with a database -------------------------------------------------------

@pytest.fixture(scope="module")
def engine():
    url = os.environ.get("SQLANY_TEST_URL")
    if not url:
        pytest.skip("SQLANY_TEST_URL is not set")
    engine = create_engine(url)
    metadata.drop_all(engine)
    metadata.create_all(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("COMMENT ON TABLE sa_child IS 'the children'")
        for n in range(1, 8):
            key = conn.execute(
                insert(parent).values(name="n%d" % n, code=n)).inserted_primary_key
            assert key == (n,)
    yield engine
    metadata.drop_all(engine)
    engine.dispose()


def test_rows_for_changing_limits(engine):
    ids = select(parent.c.id).order_by(parent.c.id)
    with engine.connect() as conn:
        for limit, offset in ((1, 0), (5, 0), (2, 3), (1, 6), (3, 1)):
            rows = conn.scalars(ids.limit(limit).offset(offset)).all()
            assert rows == list(range(1, 8))[offset:offset + limit]


def test_rows_for_changing_order(engine):
    with engine.connect() as conn:
        for first in (4, 2, 7):
            query = select(parent.c.id).order_by(
                case((parent.c.id == first, 0), else_=1), parent.c.id)
            assert conn.scalars(query.limit(1)).all() == [first]


def test_limited_subqueries_in_a_union(engine):
    low = select(parent.c.id).order_by(parent.c.id).limit(2).subquery()
    high = select(parent.c.id).order_by(parent.c.id.desc()).limit(1).subquery()
    with engine.connect() as conn:
        both = union_all(select(low.c.id), select(high.c.id)).order_by("id")
        assert conn.scalars(both).all() == [1, 2, 7]


def test_reflection(engine):
    found = inspect(engine)
    assert found.has_table("sa_child") and not found.has_table("sa_missing")
    assert {"sa_parent", "sa_child"} <= set(found.get_table_names())
    assert found.get_pk_constraint("sa_child")["constrained_columns"] == ["id"]
    assert found.get_table_comment("sa_child") == {"text": "the children"}
    assert found.get_check_constraints("sa_child") == [
        {"name": "ck_id", "sqltext": '"id" >= 0'}]
    assert {(k["name"], *k["constrained_columns"], *k["referred_columns"])
            for k in found.get_foreign_keys("sa_child")} == {
        ("fk_by_id", "parent_id", "id"), ("fk_by_code", "parent_code", "code")}
    assert {i["name"]: (i["unique"], i["column_names"])
            for i in found.get_indexes("sa_child")} == {
        "ix_plain": (False, ["parent_id"]),
        "ix_unique": (True, ["parent_id", "id"])}
    assert [u["name"] for u in found.get_unique_constraints("sa_parent")] == ["uq_code"]


def test_a_reflected_table_can_be_queried(engine):
    table = Table("sa_child", MetaData(), autoload_with=engine)
    assert [c.name for c in table.c] == ["id", "parent_id", "parent_code"]
    with engine.connect() as conn:
        assert conn.execute(select(table)).all() == []


def test_ddl_leaves_no_statement_open(engine):
    with engine.connect() as conn:
        def open_statements():
            return int(conn.exec_driver_sql(
                "SELECT connection_property('PrepStmt')").scalar())

        before = open_statements()
        for _ in range(5):
            scratch = MetaData()
            Table("sa_scratch", scratch, Column("id", Integer, primary_key=True))
            scratch.create_all(conn)
            scratch.drop_all(conn)
        assert open_statements() == before
