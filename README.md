# Agency Bot Kit — Telegram → CRM

Готовый каркас Telegram-бота для агентств: принимает заявки в диалоге, валидирует данные,
кладёт в CRM (AmoCRM / Bitrix24 / Google Sheets) и отправляет уведомление менеджеру.

> Это portfolio-демо и стартовый шаблон для платных проектов "автоматизация под клиента".
> Под каждого клиента кастомизируется за 1–3 дня: брендинг, поля, поток вопросов, интеграция.

## Что внутри

- **aiogram 3** — современный async-фреймворк для Telegram.
- **FSM-диалог** на 4 шагах: имя → телефон → запрос → подтверждение.
- **CRM-адаптеры** с единым интерфейсом: AmoCRM v4, Bitrix24 webhook, Google Sheets через Apps Script. Легко добавить свой.
- **SQLite** для дедупликации заявок (один и тот же юзер не может спамить чаще раза в 5 минут) и аудита.
- **Уведомление менеджерам** в Telegram со ссылкой на сделку в CRM.
- **Dockerfile** + конфиги для Fly.io / Railway free-tier.
- **Тесты** на pytest.

## Быстрый старт (локально)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# отредактируйте .env — минимум BOT_TOKEN и MANAGER_CHAT_IDS
mkdir -p data && DB_PATH=data/bot.db python -m app.bot
```

Получить токен бота: напишите [@BotFather](https://t.me/BotFather) → `/newbot`.
Узнать свой `chat_id`: [@userinfobot](https://t.me/userinfobot).

## Конфигурация CRM

### AmoCRM (long-lived token)

1. В AmoCRM: Настройки → Интеграции → Создать интеграцию → выпустить долгоживущий токен.
2. Заполните в `.env`:
   ```
   CRM_KIND=amocrm
   AMOCRM_SUBDOMAIN=yourcompany
   AMOCRM_LONG_TOKEN=...
   AMOCRM_PIPELINE_ID=12345        # опционально
   AMOCRM_RESPONSIBLE_USER_ID=678  # опционально
   ```

### Bitrix24 (входящий webhook)

1. Bitrix24: Приложения → Разработчикам → Другое → Входящий вебхук → CRM (lead).
2. Скопируйте URL целиком (с `/rest/<id>/<token>/`):
   ```
   CRM_KIND=bitrix24
   BITRIX_WEBHOOK_URL=https://your.bitrix24.ru/rest/1/abc.../
   ```

### Google Sheets (для совсем минимального бюджета)

См. [`docs/google_sheets_webhook.md`](docs/google_sheets_webhook.md) — Apps Script,
который превращает таблицу в endpoint. Идеально для клиентов без CRM.

## Деплой на Fly.io (бесплатно)

```bash
flyctl auth signup        # один раз
cp deploy/fly.toml ./fly.toml
# отредактируйте app = "..." на уникальное имя
fly launch --no-deploy --copy-config --name your-agency-bot
fly volumes create bot_data --size 1 --region fra
fly secrets set BOT_TOKEN=... MANAGER_CHAT_IDS=... CRM_KIND=...
fly deploy
fly logs
```

Один аккаунт Fly.io бесплатно тянет 3 shared-cpu-1x VM по 256MB — этого хватит на 3 ботов разным клиентам.

## Тесты

```bash
pip install pytest
pytest
```

## Кастомизация под клиента

Чаще всего меняется:

- **Поток вопросов** — `app/bot.py`, класс `Lead(StatesGroup)` и хендлеры. Добавить шаги: например, "город", "бюджет", "тип услуги".
- **Поля в CRM** — `app/crm.py`. AmoCRM и Bitrix24 поддерживают custom fields, добавляются в payload.
- **Welcome-текст и брендинг** — константы в начале `app/bot.py`.
- **Логика маршрутизации** — например, разные менеджеры под разные категории запросов.

## Дальнейшие апгрейды (продаются как доп.услуга)

- Inline-кнопки и категории услуг.
- Интеграция WhatsApp (Wazzup, Green API).
- Авто-ответы на типовые вопросы (FAQ через embeddings).
- Дашборд аналитики заявок (FastAPI + минимальный фронт).
- Распределение лидов между менеджерами.
- A/B тесты welcome-сообщения.

## Лицензия

MIT — используйте как основу для клиентских проектов.
