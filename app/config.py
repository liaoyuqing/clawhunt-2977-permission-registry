"""运行配置：只从环境变量读取，不落盘、不硬编码。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

DEFAULT_DATABASE_URL = "sqlite:///./app.db"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """全部字段来自环境变量；测试用 Settings.load() 重新取值即可覆盖。"""

    database_url: str
    auto_create_schema: bool
    drift_auto_insert: bool
    auth_mode: str
    lint_selftest: bool

    @classmethod
    def load(cls) -> "Settings":
        return cls(
            database_url=os.environ.get("APP_DATABASE_URL", DEFAULT_DATABASE_URL),
            auto_create_schema=_env_bool("APP_AUTO_CREATE_SCHEMA", True),
            drift_auto_insert=_env_bool("APP_PERMISSION_DRIFT_AUTO_INSERT", True),
            auth_mode=os.environ.get("APP_AUTH_MODE", "mock"),
            lint_selftest=_env_bool("PERMISSION_LINT_SELFTEST", False),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.load()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
