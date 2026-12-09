"""迁移可用性：Alembic upgrade head 在 SQLite 上能建出 permissions 表。"""
from __future__ import annotations

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from conftest import REPO_ROOT


def test_alembic_upgrade_head_on_sqlite(sqlite_url: str, monkeypatch) -> None:
    monkeypatch.setenv("APP_DATABASE_URL", sqlite_url)
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(sqlite_url)
    inspector = inspect(engine)
    assert "permissions" in inspector.get_table_names()
    columns = {col["name"] for col in inspector.get_columns("permissions")}
    assert columns == {"code", "domain", "name", "description", "is_sensitive", "created_at"}
    engine.dispose()

    command.downgrade(config, "base")
    engine = create_engine(sqlite_url)
    assert "permissions" not in inspect(engine).get_table_names()
    engine.dispose()
