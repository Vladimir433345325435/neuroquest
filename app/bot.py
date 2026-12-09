"""Telegram-бот НейроКвест (aiogram 3, режим polling).

HTTPS/webhook для Mini App — отдельный шаг задачи W0-05 (нужен домен),
поэтому бот работает в polling: HTTPS не требуется, для разработки хватит.
Команды: /start — приветствие и кнопка Mini App, /help — справка.
Профиль сохраняется в таблицу profiles, если БД настроена.

Запуск: python -m app.bot
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, WebAppInfo

from .config import settings
from .db import get_supabase

router = Router()
logger = logging.getLogger("neuroquest.bot")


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


@router.message(CommandStart())
async def cmd_start(message: Message):
    try_save_profile(message)
    kb = main_menu_kb()
    name = message.from_user.first_name if message.from_user else "друг"
    text = (
        f"Привет, {name}! 👋\n\n"
        "Это **НейроКвест** — игра, где ты прокачиваешь навыки работы "
        "с нейросетями за 5–7 минут в день.\n\n"
        "🗺 *Модуль 1:* История возникновения нейросетей — узнаешь, "
        "как идея из 1943 года дошла до ChatGPT.\n"
        "🛠 *Модуль 2:* Основы промптинга — научишься получать от ИИ "
        "то, что тебе нужно.\n\n"
        "Напиши /help, чтобы увидеть команды."
    )
    await message.answer(text, reply_markup=kb, parse_mode="Markdown")


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "Команды:\n"
        "/start — приветствие и кнопка приложения\n"
        "/help — эта справка\n\n"
        "Квесты, XP и лиги появятся в волне 1 (см. ROADMAP.md). 🚧"
    )


@router.message(F.text)
async def fallback(message: Message):
    await message.answer(
        "Пока я понимаю только /start и /help 🙂 "
        "Полноценные квесты заработают в волне 1."
    )


async def run_polling() -> None:
    logging.basicConfig(level=logging.INFO)
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN не задан — заполни .env (см. .env.example)")
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(run_polling())
