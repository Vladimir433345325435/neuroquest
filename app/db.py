"""Клиент Supabase.

Пока SUPABASE_URL и SUPABASE_SERVICE_KEY не заполнены, возвращает None —
бэкенд и бот продолжают работать без БД (каркас отвечает на запросы).
Используется service-ключ: сервер сам пишет в таблицы, RLS не мешает.
Клиентский ключ (anon) появится вместе с Mini App, не раньше W1-02.
"""

from functools import lru_cache
from typing import Any, Optional

from .config import settings


@lru_cache
def get_supabase() -> Optional[Any]:
    """Единый клиент Supabase для всего бэкенда (None = БД не настроена)."""
    if not settings.supabase_url or not settings.supabase_service_key:
        return None
    from supabase import create_client  # импорт внутри, чтобы работало без пакета

    return create_client(settings.supabase_url, settings.supabase_service_key)
