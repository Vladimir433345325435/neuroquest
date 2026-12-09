"""Настройки окружения НейроКвест.

Все секреты читаются из .env (см. .env.example). Значения по умолчанию
пустые: приложение стартует и без БД/бота, но соответствующие функции
отключены — это позволяет разрабатывать слои независимо (W1-01).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Telegram-бот
    bot_token: str = ""

    # Supabase (Postgres)
    supabase_url: str = ""
    supabase_service_key: str = ""

    # Публичный адрес Mini App (для кнопки меню в боте)
    webapp_url: str = ""

    # Слой ИИ: mock (заглушка MockEngine) | live (по решению Д1 ROADMAP)
    ai_mode: str = "mock"

    # ИИ-провайдер (OpenAI-совместимый, anyapi.ai) — для AIEngine (W1-05, X-01)
    anyapi_key: str = ""
    anyapi_base: str = ""
    llm_model: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
