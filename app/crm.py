"""CRM-адаптеры: AmoCRM, Bitrix24, Google Sheets (через Apps Script webhook).

Все адаптеры реализуют один интерфейс: create_lead(...) -> str (id в CRM).
Если CRM не настроена, используется NoOpCRM, который просто возвращает локальный id.
"""

from __future__ import annotations

import logging
from typing import Protocol

import httpx

from .config import Settings

log = logging.getLogger(__name__)


class CRMClient(Protocol):
    kind: str

    async def create_lead(
        self,
        *,
        full_name: str,
        phone: str,
        inquiry: str,
        tg_username: str | None,
    ) -> str: ...


class NoOpCRM:
    kind = "none"

    async def create_lead(
        self,
        *,
        full_name: str,
        phone: str,
        inquiry: str,
        tg_username: str | None,
    ) -> str:
        log.info("NoOpCRM: lead %s / %s / %s", full_name, phone, inquiry)
        return ""


class AmoCRM:
    """Минимальный клиент AmoCRM v4 с long-lived token.

    Создаёт контакт, затем сделку, связывает их.
    Документация: https://www.amocrm.ru/developers/content/crm_platform/leads-api
    """

    kind = "amocrm"

    def __init__(self, settings: Settings) -> None:
        if not settings.amocrm_subdomain or not settings.amocrm_long_token:
            raise RuntimeError("AmoCRM не сконфигурирован: задайте AMOCRM_SUBDOMAIN и AMOCRM_LONG_TOKEN")
        self.base = f"https://{settings.amocrm_subdomain}.amocrm.ru/api/v4"
        self.headers = {
            "Authorization": f"Bearer {settings.amocrm_long_token}",
            "Content-Type": "application/json",
        }
        self.pipeline_id = settings.amocrm_pipeline_id or None
        self.responsible_user_id = settings.amocrm_responsible_user_id or None

    async def create_lead(
        self,
        *,
        full_name: str,
        phone: str,
        inquiry: str,
        tg_username: str | None,
    ) -> str:
        async with httpx.AsyncClient(timeout=15.0, headers=self.headers) as client:
            contact_id = await self._create_contact(client, full_name, phone, tg_username)
            lead_payload: dict = {
                "name": f"Заявка из Telegram: {full_name}",
                "_embedded": {"contacts": [{"id": contact_id}]},
            }
            if self.pipeline_id:
                lead_payload["pipeline_id"] = self.pipeline_id
            if self.responsible_user_id:
                lead_payload["responsible_user_id"] = self.responsible_user_id

            r = await client.post(f"{self.base}/leads", json=[lead_payload])
            r.raise_for_status()
            data = r.json()
            lead_id = str(data["_embedded"]["leads"][0]["id"])

            note_text = f"Запрос: {inquiry}"
            if tg_username:
                note_text += f"\nTelegram: @{tg_username}"
            await client.post(
                f"{self.base}/leads/{lead_id}/notes",
                json=[{"note_type": "common", "params": {"text": note_text}}],
            )
            return lead_id

    async def _create_contact(
        self,
        client: httpx.AsyncClient,
        full_name: str,
        phone: str,
        tg_username: str | None,
    ) -> int:
        payload = [
            {
                "name": full_name,
                "custom_fields_values": [
                    {
                        "field_code": "PHONE",
                        "values": [{"value": phone, "enum_code": "WORK"}],
                    }
                ],
            }
        ]
        r = await client.post(f"{self.base}/contacts", json=payload)
        r.raise_for_status()
        return int(r.json()["_embedded"]["contacts"][0]["id"])


class Bitrix24:
    """Bitrix24 через входящий webhook.

    Webhook URL вида: https://your.bitrix24.ru/rest/<user>/<token>/
    Метод crm.lead.add: https://dev.1c-bitrix.ru/rest_help/crm/leads/crm_lead_add.php
    """

    kind = "bitrix24"

    def __init__(self, settings: Settings) -> None:
        if not settings.bitrix_webhook_url:
            raise RuntimeError("Bitrix24 не сконфигурирован: задайте BITRIX_WEBHOOK_URL")
        self.url = settings.bitrix_webhook_url.rstrip("/") + "/crm.lead.add.json"

    async def create_lead(
        self,
        *,
        full_name: str,
        phone: str,
        inquiry: str,
        tg_username: str | None,
    ) -> str:
        comments = inquiry
        if tg_username:
            comments += f"\nTelegram: @{tg_username}"
        payload = {
            "fields": {
                "TITLE": f"Заявка из Telegram: {full_name}",
                "NAME": full_name,
                "PHONE": [{"VALUE": phone, "VALUE_TYPE": "WORK"}],
                "SOURCE_ID": "OTHER",
                "COMMENTS": comments,
            }
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(self.url, json=payload)
            r.raise_for_status()
            data = r.json()
            if "result" not in data:
                raise RuntimeError(f"Bitrix24 error: {data}")
            return str(data["result"])


class SheetsWebhook:
    """Google Sheets через Apps Script веб-приложение.

    Самый простой вариант для $0 бюджета: Apps Script доступен бесплатно,
    превращает sheet в endpoint. См. docs/google_sheets_webhook.md.
    """

    kind = "sheets"

    def __init__(self, settings: Settings) -> None:
        if not settings.sheets_webhook_url:
            raise RuntimeError("Sheets не сконфигурирован: задайте SHEETS_WEBHOOK_URL")
        self.url = settings.sheets_webhook_url

    async def create_lead(
        self,
        *,
        full_name: str,
        phone: str,
        inquiry: str,
        tg_username: str | None,
    ) -> str:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                self.url,
                json={
                    "full_name": full_name,
                    "phone": phone,
                    "inquiry": inquiry,
                    "tg_username": tg_username or "",
                },
            )
            r.raise_for_status()
            try:
                return str(r.json().get("row", ""))
            except Exception:
                return r.text.strip()


def build_crm(settings: Settings) -> CRMClient:
    if settings.crm_kind == "amocrm":
        return AmoCRM(settings)
    if settings.crm_kind == "bitrix24":
        return Bitrix24(settings)
    if settings.crm_kind == "sheets":
        return SheetsWebhook(settings)
    return NoOpCRM()
