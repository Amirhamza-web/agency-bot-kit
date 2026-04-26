"""Конфигурация из переменных окружения."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

CrmKind = Literal["amocrm", "bitrix24", "sheets", "none"]


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def _optional(name: str, default: str = "") -> str:
    return os.getenv(name, default)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    manager_chat_ids: tuple[int, ...]
    crm_kind: CrmKind
    amocrm_subdomain: str
    amocrm_long_token: str
    amocrm_pipeline_id: int
    amocrm_responsible_user_id: int
    bitrix_webhook_url: str
    sheets_webhook_url: str
    db_path: str
    log_level: str

    @staticmethod
    def load() -> "Settings":
        kind: CrmKind = _optional("CRM_KIND", "none").lower()  # type: ignore[assignment]
        if kind not in ("amocrm", "bitrix24", "sheets", "none"):
            raise RuntimeError(f"Invalid CRM_KIND: {kind}")

        manager_ids_raw = _optional("MANAGER_CHAT_IDS", "")
        manager_ids = tuple(
            int(chunk) for chunk in manager_ids_raw.split(",") if chunk.strip()
        )

        return Settings(
            bot_token=_required("BOT_TOKEN"),
            manager_chat_ids=manager_ids,
            crm_kind=kind,
            amocrm_subdomain=_optional("AMOCRM_SUBDOMAIN"),
            amocrm_long_token=_optional("AMOCRM_LONG_TOKEN"),
            amocrm_pipeline_id=int(_optional("AMOCRM_PIPELINE_ID", "0") or "0"),
            amocrm_responsible_user_id=int(
                _optional("AMOCRM_RESPONSIBLE_USER_ID", "0") or "0"
            ),
            bitrix_webhook_url=_optional("BITRIX_WEBHOOK_URL"),
            sheets_webhook_url=_optional("SHEETS_WEBHOOK_URL"),
            db_path=_optional("DB_PATH", "/data/bot.db"),
            log_level=_optional("LOG_LEVEL", "INFO"),
        )
