"""API НейроКвест для Mini App (каркас, W1-01).

Пока это: проверка живости (/health), пинг версии и заготовка группы
/api/v1. Бизнес-эндпоинты (профиль, квесты, вердикты) добавляются в волну 1
по учебной программе и спецификации. Запуск: uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import get_supabase
from .routes_users import router as users_router

app = FastAPI(
    title="НейроКвест API",
    version="0.1.0",
    description="Бэкенд Telegram Mini App «НейроКвест»",
)

# Mini App открывается внутри Telegram — CORS открыт, авторизацию даёт
# проверка initData (добавляется в W1-02, когда появится фронтенд)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    """Живость сервиса и конфигурации. Используется CI и мониторингом."""
    return {
        "status": "ok",
        "service": "neuroquest-backend",
        "ai_mode": settings.ai_mode,  # по решению Д1: mock до появления ключа
        "bot_configured": bool(settings.bot_token),
        "db_configured": get_supabase() is not None,
        "webapp_configured": bool(settings.webapp_url),
    }


@app.get("/api/v1/ping")
def ping():
    return {"pong": True, "api_version": "v1"}


# Профиль, вход и онбординг (W1-02, функции 1–3)
app.include_router(users_router)
