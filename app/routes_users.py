"""Профиль, вход и онбординг (W1-02, функции 1–3 спецификации).

Вход без ввода символов: Mini App присылает Telegram initData — подпись
проверяется в app/auth.py, профиль создаётся/находится автоматически
(критерий W1-02). Каждый запрос Mini App несёт заголовок
X-Telegram-Init-Data: подпись валидируется на сервере заново, отдельный
токен-хранилище не нужно.

Если БД недоступна (schema.sql не применена), включается демо-режим:
профили держатся в памяти процесса, контракт ответов тот же. Решение Д1:
отсутствие БД не блокирует разработку и показ продукта.
"""

import logging

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from .auth import validate_init_data
from .db import get_supabase

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("neuroquest.users")

# Демо-хранилище: telegram_id -> профиль (живёт в памяти процесса)
_memory_profiles: dict[int, dict] = {}

AGE_GROUPS = {"10–12 лет", "13–15 лет", "16–17 лет", "18 и старше"}
GOALS = {"Сдать ОГЭ/ЕГЭ", "Интересно самому", "Научные конкурсы", "Свой проект с ИИ"}
FORMATS = {"Короткие карточки", "Практика с ИИ", "Тесты и дуэли", "Истории и квесты"}


class AuthInitIn(BaseModel):
    init_data: str = ""


class OnboardingIn(BaseModel):
    age_group: str | None = None
    goal: str | None = None
    fav_format: str | None = None


def _user_from_str(init_data: str) -> dict:
    """Валидирует строку initData; 401, если подпись неверна."""
    user = validate_init_data(init_data or "")
    if user is None:
        raise HTTPException(status_code=401, detail="Подпись Telegram недействительна")
    return {"id": user.id, "first_name": user.first_name, "username": user.username}


def _user_from_header(x_telegram_init_data: str) -> dict:
    return _user_from_str(x_telegram_init_data)


def _demo_profile(tg_id: int, first_name: str, username: str) -> dict:
    return {
        "id": f"demo-{tg_id}",
        "telegram_id": tg_id,
        "username": username,
        "first_name": first_name,
        "xp": 0,
        "level": 1,
        "coins": 0,
        "streak_days": 0,
        "trial_used": False,
        "onboarded": False,
        "age_group": None,
        "goal": None,
        "fav_format": None,
    }


def _load_profile(user: dict) -> tuple[dict, bool]:
    """Ищет/создаёт профиль: в БД, если доступна, иначе демо в памяти."""
    supabase = get_supabase()
    if supabase is not None:
        try:
            supabase.table("profiles").upsert(
                {
                    "telegram_id": user["id"],
                    "username": user["username"],
                    "first_name": user["first_name"],
                },
                on_conflict="telegram_id",
            ).execute()
            row = (
                supabase.table("profiles")
                .select("*")
                .eq("telegram_id", user["id"])
                .limit(1)
                .execute()
            )
            if row.data:
                return row.data[0], False
        except Exception as exc:  # noqa: BLE001 — схема может быть не применена
            logger.warning("БД недоступна, включён демо-режим: %s", exc)
    profile = _memory_profiles.get(user["id"])
    if profile is None:
        profile = _demo_profile(user["id"], user["first_name"], user["username"])
        _memory_profiles[user["id"]] = profile
    return profile, True


def _save_onboarding(user: dict, data: OnboardingIn) -> tuple[dict, bool]:
    if data.age_group is not None and data.age_group not in AGE_GROUPS:
        raise HTTPException(status_code=400, detail="Неизвестный вариант age_group")
    if data.goal is not None and data.goal not in GOALS:
        raise HTTPException(status_code=400, detail="Неизвестный вариант goal")
    if data.fav_format is not None and data.fav_format not in FORMATS:
        raise HTTPException(status_code=400, detail="Неизвестный вариант fav_format")

    supabase = get_supabase()
    if supabase is not None:
        try:
            update = {"onboarded": True}
            if data.age_group is not None:
                update["age_group"] = data.age_group
            if data.goal is not None:
                update["goal"] = data.goal
            if data.fav_format is not None:
                update["fav_format"] = data.fav_format
            row = (
                supabase.table("profiles")
                .update(update)
                .eq("telegram_id", user["id"])
                .execute()
            )
            if row.data:
                profile = row.data[0]
                # Метрика воронки (функция 35): онбординг завершён
                try:
                    supabase.table("metric_events").insert(
                        {
                            "profile_id": profile.get("id"),
                            "name": "onboarding_completed",
                            "props": {k: v for k, v in update.items() if k != "onboarded"},
                        }
                    ).execute()
                except Exception:  # noqa: BLE001 — метрика не роняет ответ
                    pass
                return profile, False
        except Exception as exc:  # noqa: BLE001
            logger.warning("БД недоступна при сохранении онбординга: %s", exc)

    profile = _memory_profiles.get(user["id"])
    if profile is None:
        profile = _demo_profile(user["id"], user["first_name"], user["username"])
        _memory_profiles[user["id"]] = profile
    profile["onboarded"] = True
    if data.age_group is not None:
        profile["age_group"] = data.age_group
    if data.goal is not None:
        profile["goal"] = data.goal
    if data.fav_format is not None:
        profile["fav_format"] = data.fav_format
    return profile, True


@router.post("/auth/init")
def auth_init(body: AuthInitIn):
    """Вход в Mini App: профиль создаётся без единого введённого символа."""
    user = _user_from_str(body.init_data)
    profile, demo = _load_profile(user)
    return {"profile": profile, "demo": demo}


@router.get("/me")
def me(x_telegram_init_data: str = Header(default="")):
    user = _user_from_header(x_telegram_init_data)
    profile, demo = _load_profile(user)
    return {"profile": profile, "demo": demo}


@router.post("/onboarding")
def onboarding(
    body: OnboardingIn, x_telegram_init_data: str = Header(default="")
):
    user = _user_from_header(x_telegram_init_data)
    profile, demo = _save_onboarding(user, body)
    return {"profile": profile, "demo": demo}
