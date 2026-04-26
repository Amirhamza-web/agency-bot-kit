"""Telegram-бот для приёма заявок → CRM + уведомление менеджеру.

Стек: aiogram 3 (async), FSM на MemoryStorage, httpx для CRM.
Поток: /start → имя → телефон → запрос → подтверждение → CRM + уведомление.
"""

from __future__ import annotations

import asyncio
import logging
from html import escape

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from . import storage
from .config import Settings
from .crm import build_crm
from .validators import normalize_inquiry, normalize_name, normalize_phone

log = logging.getLogger(__name__)
router = Router()


class Lead(StatesGroup):
    name = State()
    phone = State()
    inquiry = State()
    confirm = State()


WELCOME = (
    "👋 Здравствуйте! Это бот для приёма заявок.\n\n"
    "Я задам три коротких вопроса и передам заявку менеджеру. "
    "Ответ обычно в течение рабочего дня.\n\n"
    "Чтобы прервать диалог — отправьте /cancel."
)

ASK_NAME = "Как к вам обращаться? (Имя или Имя Фамилия)"
ASK_PHONE = (
    "Спасибо! Теперь телефон для связи.\n\n"
    "Можно нажать кнопку ниже, чтобы поделиться номером, или ввести вручную."
)
ASK_INQUIRY = "Коротко опишите, чем мы можем помочь. (1–3 предложения)"
CONFIRM_TMPL = (
    "Проверьте данные:\n\n"
    "👤 <b>Имя:</b> {name}\n"
    "📞 <b>Телефон:</b> {phone}\n"
    "📝 <b>Запрос:</b> {inquiry}\n\n"
    "Отправляем менеджеру?"
)
DONE = "Готово! Заявка передана менеджеру. Мы свяжемся с вами в ближайшее время."
CANCELLED = "Диалог сброшен. Чтобы начать заново — /start."
TOO_SOON = "Вы недавно уже оставили заявку. Менеджер с вами свяжется."
INVALID_NAME = "Имя выглядит странно. Введите 2–100 символов, только буквы."
INVALID_PHONE = "Не похоже на телефон. Пример: +79991234567"
INVALID_INQUIRY = "Сообщение слишком короткое или длинное. Попробуйте 3–2000 символов."


def kb_phone() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Поделиться номером", request_contact=True)],
            [KeyboardButton(text="Ввести вручную")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_confirm() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Отправить"), KeyboardButton(text="✏️ Изменить")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@router.message(CommandStart())
async def on_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(WELCOME, reply_markup=ReplyKeyboardRemove())
    await message.answer(ASK_NAME)
    await state.set_state(Lead.name)


@router.message(Command("cancel"))
async def on_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(CANCELLED, reply_markup=ReplyKeyboardRemove())


@router.message(Lead.name)
async def on_name(message: Message, state: FSMContext) -> None:
    name = normalize_name(message.text or "")
    if not name:
        await message.answer(INVALID_NAME)
        return
    await state.update_data(name=name)
    await message.answer(ASK_PHONE, reply_markup=kb_phone())
    await state.set_state(Lead.phone)


@router.message(Lead.phone, F.contact)
async def on_phone_contact(message: Message, state: FSMContext) -> None:
    phone = normalize_phone(message.contact.phone_number) if message.contact else None
    if not phone:
        await message.answer(INVALID_PHONE)
        return
    await state.update_data(phone=phone)
    await message.answer(ASK_INQUIRY, reply_markup=ReplyKeyboardRemove())
    await state.set_state(Lead.inquiry)


@router.message(Lead.phone)
async def on_phone_text(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if text == "Ввести вручную":
        await message.answer("Введите номер в формате +79991234567")
        return
    phone = normalize_phone(text)
    if not phone:
        await message.answer(INVALID_PHONE)
        return
    await state.update_data(phone=phone)
    await message.answer(ASK_INQUIRY, reply_markup=ReplyKeyboardRemove())
    await state.set_state(Lead.inquiry)


@router.message(Lead.inquiry)
async def on_inquiry(message: Message, state: FSMContext) -> None:
    inquiry = normalize_inquiry(message.text or "")
    if not inquiry:
        await message.answer(INVALID_INQUIRY)
        return
    data = await state.update_data(inquiry=inquiry)
    await message.answer(
        CONFIRM_TMPL.format(
            name=escape(data["name"]),
            phone=escape(data["phone"]),
            inquiry=escape(inquiry),
        ),
        reply_markup=kb_confirm(),
    )
    await state.set_state(Lead.confirm)


@router.message(Lead.confirm)
async def on_confirm(message: Message, state: FSMContext, settings: Settings, bot: Bot) -> None:
    text = (message.text or "").strip()
    if text.startswith("✏️") or text.lower() == "изменить":
        await state.clear()
        await message.answer("Начнём заново.", reply_markup=ReplyKeyboardRemove())
        await message.answer(ASK_NAME)
        await state.set_state(Lead.name)
        return
    if not (text.startswith("✅") or text.lower() == "отправить"):
        await message.answer("Нажмите «Отправить» или «Изменить».")
        return

    user = message.from_user
    assert user is not None

    if storage.recent_lead_for_user(settings.db_path, user.id):
        await message.answer(TOO_SOON, reply_markup=ReplyKeyboardRemove())
        await state.clear()
        return

    data = await state.get_data()
    lead_id = storage.save_lead(
        settings.db_path,
        tg_user_id=user.id,
        tg_username=user.username,
        full_name=data["name"],
        phone=data["phone"],
        inquiry=data["inquiry"],
    )

    crm = build_crm(settings)
    crm_id = ""
    try:
        crm_id = await crm.create_lead(
            full_name=data["name"],
            phone=data["phone"],
            inquiry=data["inquiry"],
            tg_username=user.username,
        )
        if crm_id:
            storage.mark_delivered(settings.db_path, lead_id, crm_id, crm.kind)
    except Exception as exc:  # noqa: BLE001 — логируем, не падаем
        log.exception("CRM error: %s", exc)

    await message.answer(DONE, reply_markup=ReplyKeyboardRemove())
    await state.clear()
    await _notify_managers(bot, settings, data, user.username, crm_id, crm.kind)


async def _notify_managers(
    bot: Bot,
    settings: Settings,
    data: dict,
    tg_username: str | None,
    crm_id: str,
    crm_kind: str,
) -> None:
    if not settings.manager_chat_ids:
        return
    crm_line = ""
    if crm_id and crm_kind == "amocrm" and settings.amocrm_subdomain:
        crm_line = (
            f"\n🔗 https://{settings.amocrm_subdomain}.amocrm.ru/leads/detail/{crm_id}"
        )
    elif crm_id:
        crm_line = f"\n🔗 CRM ID: {escape(str(crm_id))} ({escape(crm_kind)})"

    tg_line = f"\n💬 @{escape(tg_username)}" if tg_username else ""

    text = (
        "🆕 <b>Новая заявка</b>\n\n"
        f"👤 {escape(data['name'])}\n"
        f"📞 {escape(data['phone'])}\n"
        f"📝 {escape(data['inquiry'])}"
        f"{tg_line}{crm_line}"
    )
    for chat_id in settings.manager_chat_ids:
        try:
            await bot.send_message(chat_id, text)
        except Exception as exc:  # noqa: BLE001
            log.warning("Failed to notify manager %s: %s", chat_id, exc)


async def main() -> None:
    settings = Settings.load()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    storage.init_db(settings.db_path)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp["settings"] = settings
    dp.include_router(router)

    log.info("Bot starting (CRM: %s)", settings.crm_kind)
    await dp.start_polling(bot, settings=settings)


if __name__ == "__main__":
    asyncio.run(main())
