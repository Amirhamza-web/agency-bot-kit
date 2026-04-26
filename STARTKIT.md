# Стартовый пакет — содержание

Этот репозиторий — не просто демо-бот, а полный пакет для старта фриланс-направления "автоматизация под агентства".

## Карта файлов

### 🤖 Код демо-бота
- [`app/bot.py`](app/bot.py) — Telegram-бот, FSM-диалог, валидация.
- [`app/crm.py`](app/crm.py) — адаптеры для AmoCRM / Bitrix24 / Google Sheets.
- [`app/storage.py`](app/storage.py) — SQLite, дедупликация заявок.
- [`app/validators.py`](app/validators.py) — нормализация телефонов и имён.
- [`app/config.py`](app/config.py) — настройки из env.
- [`tests/`](tests/) — тесты на pytest.
- [`Dockerfile`](Dockerfile) + [`deploy/fly.toml`](deploy/fly.toml) — деплой.
- [`.env.example`](.env.example) — образец переменных.

### 📋 Шаблоны (templates/)
- [`outreach_kwork.md`](templates/outreach_kwork.md) — 4 шаблона откликов на Kwork под разные типы заказов.
- [`outreach_telegram_cold.md`](templates/outreach_telegram_cold.md) — холодные DM в Telegram-чатах.
- [`outreach_habr.md`](templates/outreach_habr.md) — отклики на Хабр Фриланс.
- [`discovery_call_checklist.md`](templates/discovery_call_checklist.md) — что спрашивать на первом созвоне.
- [`proposal_template.md`](templates/proposal_template.md) — шаблон КП на одну страницу.
- [`pricing_tiers.md`](templates/pricing_tiers.md) — 4 тарифа с составом и сроками.
- [`payment_safety.md`](templates/payment_safety.md) — самозанятость/ИП, эскроу, защита от scope creep.

### 📚 Документация (docs/)
- [`deploy_free_tier.md`](docs/deploy_free_tier.md) — Fly.io / Railway / Render / VPS.
- [`google_sheets_webhook.md`](docs/google_sheets_webhook.md) — Sheets как мини-CRM.
- [`outreach_channels.md`](docs/outreach_channels.md) — топ-3 биржи + Telegram-чаты + холодный outbound.

### 🗓️ Playbook
- [`PLAYBOOK.md`](PLAYBOOK.md) — день за днём, первая неделя от 0 до оплаты.

## Как пользоваться

1. **Сегодня:** [`PLAYBOOK.md`](PLAYBOOK.md) → день 1.
2. **Перед откликом:** [`templates/outreach_kwork.md`](templates/outreach_kwork.md).
3. **После ответа клиента:** [`templates/discovery_call_checklist.md`](templates/discovery_call_checklist.md).
4. **После созвона:** [`templates/proposal_template.md`](templates/proposal_template.md).
5. **Перед сделкой:** [`templates/payment_safety.md`](templates/payment_safety.md).
6. **При работе:** код в `app/`, кастомизировать под клиента.

## Лицензия

MIT. Используйте, форкайте, продавайте клиентам — любое использование разрешено.
