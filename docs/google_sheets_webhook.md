# Google Sheets как CRM (free tier)

Для клиентов без AmoCRM/Bitrix — самый простой и бесплатный вариант: Google Sheets +
Apps Script web app в роли webhook.

## Шаги

1. Создайте новую таблицу. На первом листе в строке 1 напишите заголовки:
   `created_at | full_name | phone | inquiry | tg_username`.
2. В таблице: **Расширения → Apps Script**. В редакторе — вставьте код ниже.
3. Нажмите **Развернуть → Новое развёртывание → Веб-приложение**:
   - Выполнить от имени: ваш аккаунт.
   - Доступ: "Все" (Anyone).
4. Скопируйте URL развёртывания — это `SHEETS_WEBHOOK_URL` для бота.

## Код Apps Script

```javascript
function doPost(e) {
  const data = JSON.parse(e.postData.contents);
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
  const row = [
    new Date().toISOString(),
    data.full_name || '',
    data.phone || '',
    data.inquiry || '',
    data.tg_username || '',
  ];
  sheet.appendRow(row);
  return ContentService
    .createTextOutput(JSON.stringify({ ok: true, row: sheet.getLastRow() }))
    .setMimeType(ContentService.MimeType.JSON);
}
```

## Почему это работает

- Apps Script бесплатный, лимиты огромные для приёма заявок (тысячи в день).
- Клиенту легко смотреть таблицу — никакого нового интерфейса учить не надо.
- Можно поверх навесить уведомления в Slack/Email прямо из Apps Script.

## Минусы (важно сказать клиенту)

- Нет поиска по сделкам / воронок / статусов как в полноценной CRM.
- При большом потоке (>200 в день) — медленно. Тогда мигрируем в AmoCRM/Bitrix.
