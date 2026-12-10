"""Проверка подписи Telegram Mini App initData (W1-02, функция 1).

Mini App получает initData от Telegram; подпись — HMAC-SHA256 по алгоритму
документации Telegram: secret = HMAC("WebAppData", bot_token), hash =
HMAC(secret, data_check_string). Неверная подпись -> 401 на эндпоинтах
профиля. auth_date старше 7 дней отклоняется (защита от старых скриншотов
данных), но «свежие» долго открытые сессии проходят.
"""

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qs

from .config import settings

MAX_AUTH_AGE_SECONDS = 7 * 24 * 3600


@dataclass(frozen=True)
class TelegramUser:
    id: int
    first_name: str = ""
    username: str = ""


def validate_init_data(init_data: str) -> TelegramUser | None:
    """Возвращает TelegramUser, если подпись initData верна и свежа."""
    if not settings.bot_token or not init_data:
        return None
    pairs = parse_qs(init_data, keep_blank_values=True)
    received_hash = pairs.get("hash", [""])[0]
    if not received_hash:
        return None
    data_check_string = "\n".join(
        f"{key}={values[0]}" for key, values in sorted(pairs.items()) if key != "hash"
    )
    secret_key = hmac.new(
        b"WebAppData", settings.bot_token.encode(), hashlib.sha256
    ).digest()
    calculated = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        return None
    try:
        auth_date = int(pairs.get("auth_date", ["0"])[0])
    except ValueError:
        return None
    if auth_date and time.time() - auth_date > MAX_AUTH_AGE_SECONDS:
        return None
    try:
        raw_user = json.loads(pairs.get("user", ["{}"])[0])
    except json.JSONDecodeError:
        return None
    if not isinstance(raw_user, dict) or "id" not in raw_user:
        return None
    try:
        tg_id = int(raw_user["id"])
    except (TypeError, ValueError):
        return None
    return TelegramUser(
        id=tg_id,
        first_name=str(raw_user.get("first_name", ""))[:64],
        username=str(raw_user.get("username", ""))[:64],
    )
