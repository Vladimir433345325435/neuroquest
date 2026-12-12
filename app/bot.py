"""Telegram-бот НейроКвест (aiogram 3, режим polling).

HTTPS/webhook для Mini App — отдельный шаг задачи W0-05 (нужен домен),
поэтому бот работает в polling: HTTPS не требуется, для разработки хватит.

Оформление (2026-12-12):
- /start отправляет фирменный баннер (баннер хостится на GitHub Pages рядом
  с приложением) и структурированное приветствие с инлайн-кнопками:
  открыть Mini App, «Что внутри», «Пригласить друга».
- Команды регистрируются через set_my_commands при старте.
- Профиль сохраняется в таблицу profiles, если БД настроена.

Запуск: python -m app.bot
"""

import asyncio
import html
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from .config import settings
from .db import get_supabase

router = Router()
logger = logging.getLogger("neuroquest.bot")

# Баннер лежит в корне репозитория рядом с index.html (GitHub Pages)
BANNER_URL = "https://vladimir433345325435.github.io/neuroquest/banner.png"
BOT_LINK = "https://t.me/AILerningapp_bot"


def main_menu_kb() -> ReplyKeyboardMarkup | None:
    """Кнопка меню с Mini App; без WEBAPP_URL (пока нет домена) не показывается."""
    if not settings.webapp_url:
        return None
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="🚀 Открыть НейроКвест",
                    web_app=WebAppInfo(url=settings.webapp_url),
                )
            ]
        ],
        resize_keyboard=True,
    )


def inline_kb() -> InlineKeyboardMarkup:
    """Инлайн-кнопки под приветствием: приложение, состав курса, приглашение."""
    rows: list[list[InlineKeyboardButton]] = []
    if settings.webapp_url:
        rows.append(
            [
                InlineKeyboardButton(
                    text="🚀 Открыть НейроКвест",
                    web_app=WebAppInfo(url=settings.webapp_url),
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(
                text="🧭 Что внутри курса", callback_data="what_inside"
            )
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(
                text="🎁 Пригласить друга",
                switch_inline_query=(
                    "Пройди НейроКвест — игру про нейросети прямо в Telegram: "
                    f"{BOT_LINK}"
                ),
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def try_save_profile(message: Message) -> None:
    """Создаёт/обновляет профиль по telegram_id. Ошибка БД не роняет бота:
    схему из schema.sql применяют в Supabase отдельно."""
    supabase = get_supabase()
    if supabase is None or message.from_user is None:
        return
    try:
        supabase.table("profiles").upsert(
            {
                "telegram_id": message.from_user.id,
                "username": message.from_user.username,
                "first_name": message.from_user.first_name,
            },
            on_conflict="telegram_id",
        ).execute()
    except Exception as exc:  # noqa: BLE001 — каркас не должен падать без схемы
        logger.warning("Профиль не сохранён (применена ли schema.sql?): %s", exc)


START_TEXT = (
    "🎓 <b>Привет, {name}!</b>\n\n"
    "Это <b>НейроКвест</b> — игра, где ты прокачиваешь навыки работы с "
    "нейросетями за 5–7 минут в день.\n\n"
    "<b>Что тебя ждёт:</b>\n"
    "🗺 <b>Модуль 1</b> — история нейросетей: как идея 1943 года дошла до "
    "ChatGPT.\n"
    "🛠 <b>Модуль 2</b> — основы промптинга: получать от ИИ то, что тебе "
    "нужно.\n\n"
    "⚔️ XP и уровни · 🔥 стрики · 🏆 достижения · 📜 сертификаты после "
    "модулей\n\n"
    "👆 Кнопки ниже: приложение открывается прямо в Telegram."
)

INSIDE_TEXT = (
    "🧭 <b>Что внутри НейроКвеста</b>\n\n"
    "Учебная программа строгой лестницей:\n"
    "📚 <b>11 модулей</b> — от нейрона 1943 года до собственного проекта\n"
    "🗂 <b>55 подтем</b> — по 6 составных карточек в каждой\n"
    "✅ <b>Тест с вариантами</b> после каждой подтемы\n"
    "🎯 <b>Финальный тест модуля</b> с зачётом от 8 из 10\n"
    "📰 Полка «Свежее» — свежие выпуски про ИИ, доступны сразу\n\n"
    "За карточки и тесты начисляются XP, растут уровень и стрик, открываются "
    "достижения, а после модулей выдаются сертификаты.\n\n"
    "Нажми «🚀 Открыть НейроКвест» — и вперёд!"
)

HELP_TEXT = (
    "<b>Команды бота:</b>\n"
    "/start — приветствие и кнопки приложения\n"
    "/help — эта справка\n\n"
    "<b>Частые вопросы:</b>\n"
    "· Прогресс хранится в приложении (экспорт/импорт кодом — в профиле).\n"
    "· Уроки короткие: одна карточка — около двух минут.\n"
    "· Блиц-повторение включается из профиля, когда накопились записи."
)

FALLBACK_TEXT = (
    "Пока я понимаю только /start и /help 🙂\n"
    "Учёба идёт в приложении: нажми «🚀 Открыть НейроКвест» под этим "
    "сообщением."
)


async def send_start(message: Message, name: str) -> None:
    """Баннер + приветствие. Баннер на стороне Telegram может не скачаться —
    тогда молча отправляем только текст, старт не ломается."""
    kb = main_menu_kb()
    try:
        await message.answer_photo(
            photo=BANNER_URL,
            caption="🎓 <b>НейроКвест</b> — нейросети с нуля, играя",
            reply_markup=kb,
        )
    except Exception as exc:  # noqa: BLE001 — баннер не критичен для старта
        logger.warning("Баннер не отправился (%s) — стартую без картинки", exc)
        await message.answer("🎓 <b>НейроКвест</b>", reply_markup=kb)
    await message.answer(
        START_TEXT.format(name=html.escape(name)),
        reply_markup=inline_kb(),
    )


@router.message(CommandStart())
async def cmd_start(message: Message):
    try_save_profile(message)
    name = message.from_user.first_name if message.from_user else "друг"
    await send_start(message, name)


@router.callback_query(F.data == "what_inside")
async def cb_what_inside(cq: CallbackQuery):
    await cq.answer()
    if cq.message is not None:
        await cq.message.answer(INSIDE_TEXT, reply_markup=inline_kb())


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(HELP_TEXT)


@router.message(F.text)
async def fallback(message: Message):
    await message.answer(FALLBACK_TEXT)


async def run_polling() -> None:
    logging.basicConfig(level=logging.INFO)
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN не задан — заполни .env (см. .env.example)")
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Открыть учебную программу"),
            BotCommand(command="help", description="Как проходить курс"),
        ]
    )
    dp = Dispatcher()
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(run_polling())
