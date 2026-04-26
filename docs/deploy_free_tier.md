# Деплой на бесплатный хостинг

## Fly.io (рекомендую как основной)

**Что бесплатно:** 3 shared-cpu-1x VM по 256MB RAM + 3GB persistent volume. Хватит на 3 ботов.

### Подготовка

```bash
# Установка flyctl (Linux/Mac)
curl -L https://fly.io/install.sh | sh
# Или через brew: brew install flyctl

flyctl auth signup    # один раз — нужна банковская карта (но не списывают)
```

### Первый деплой бота

```bash
cd agency-bot-kit
cp deploy/fly.toml ./fly.toml

# Поменяйте app = "your-agency-bot" на уникальное имя в fly.toml
sed -i 's/your-agency-bot/client1-leadbot/' fly.toml

# Создаём приложение (без деплоя)
fly launch --no-deploy --copy-config --name client1-leadbot

# Создаём volume для SQLite
fly volumes create bot_data --size 1 --region fra

# Прокидываем секреты
fly secrets set \
  BOT_TOKEN="123:AAExampleToken" \
  MANAGER_CHAT_IDS="123456789" \
  CRM_KIND="amocrm" \
  AMOCRM_SUBDOMAIN="clientcompany" \
  AMOCRM_LONG_TOKEN="eyJ0..."

# Деплой
fly deploy

# Проверить логи
fly logs
```

### Полезные команды на потом

```bash
fly status                    # состояние приложения
fly logs                      # логи в реальном времени
fly ssh console               # зайти в контейнер
fly secrets list              # посмотреть какие секреты установлены
fly scale count 0             # остановить (приостановить биллинг)
fly scale count 1             # запустить обратно
fly apps destroy myapp        # удалить полностью
```

## Railway (запасной вариант)

**Что бесплатно:** $5 кредитов в месяц. Хватит на ~500 часов работы маленького контейнера → 1 бот круглосуточно.

```bash
npm i -g @railway/cli
railway login
railway init
railway up    # деплоит из текущей папки
railway variables set BOT_TOKEN=... MANAGER_CHAT_IDS=...
```

Railway плох тем, что не имеет постоянных volume на бесплатном тарифе. Для бота с SQLite это критично — после рестарта данные потеряются. Решения:
1. Использовать Postgres (Railway даёт бесплатно).
2. Использовать Google Sheets как persistence (см. `docs/google_sheets_webhook.md`).

## Render.com

Аналогично Railway — есть бесплатный тариф, но контейнер засыпает после 15 минут бездействия. Для Telegram-бота с long-polling это нормально (бот сам проснётся при новом сообщении), но первый ответ будет с задержкой 5–10 секунд.

## Свой VPS (когда клиентов 5+)

Когда у вас 5+ ботов в работе — выгоднее купить один VPS:
- **Beget VPS** — от 250 ₽/мес, RU
- **Selectel** — от 200 ₽/мес, RU
- **Hetzner CX11** — €4.51/мес, EU (~440 ₽)

На одном CX11 спокойно крутится 20+ ботов через docker-compose. Себестоимость хостинга на бот → ~25 ₽/мес.

### docker-compose для нескольких ботов

```yaml
version: "3.9"
services:
  client1-bot:
    build: ./agency-bot-kit
    env_file: ./envs/client1.env
    volumes:
      - ./data/client1:/data
    restart: unless-stopped

  client2-bot:
    build: ./agency-bot-kit
    env_file: ./envs/client2.env
    volumes:
      - ./data/client2:/data
    restart: unless-stopped
```

## Мониторинг

Минимум, что должно быть для каждого клиента:
- **Healthcheck** — endpoint `/health` или `getMe` Telegram API раз в 5 минут (через UptimeRobot, бесплатно).
- **Алерт менеджеру при падении** — UptimeRobot шлёт в Telegram-канал.
- **Логи в Sentry** (бесплатный тариф 5k событий/мес) — для отлова исключений в проде.
