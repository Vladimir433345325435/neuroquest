-- НейроКвест: базовая схема БД (каркас W1-01, раздел 13 спецификации).
-- Применяется в Supabase: Dashboard → SQL Editor → вставить и выполнить.
-- Service-ключ бэкенда пишет напрямую, RLS-политики добавляются вместе
-- с клиентской частью (anon-ключ) в W1-02.

create extension if not exists "pgcrypto";

-- Профили пользователей (функция 2 спецификации: профиль без ввода данных)
create table if not exists profiles (
    id          uuid primary key default gen_random_uuid(),
    telegram_id bigint unique not null,
    username    text,
    first_name  text,
    xp          integer not null default 0,
    level       integer not null default 1,
    coins       integer not null default 0,
    streak_days integer not null default 0,
    trial_used  boolean not null default false,
    onboarded   boolean not null default false,   -- W1-02: опрос 3 вопросов пройден
    age_group   text,                             -- ответы онбординга
    goal        text,
    fav_format  text,
    created_at  timestamptz not null default now()
);

-- Треки (в терминах учебной программы — модули)
create table if not exists tracks (
    id          uuid primary key default gen_random_uuid(),
    slug        text unique not null,
    title       text not null,
    description text,
    is_active   boolean not null default true
);

-- Квесты (темы программы); карточки, практика и тест — в task_spec (jsonb)
create table if not exists quests (
    id           uuid primary key default gen_random_uuid(),
    track_id     uuid references tracks(id) on delete cascade,
    slug         text unique not null,
    title        text not null,
    order_index  integer not null default 0,
    task_spec    jsonb not null default '{}'::jsonb,
    is_published boolean not null default false,
    created_at   timestamptz not null default now()
);

-- Прогресс по квестам (функции 6–8: практика, проверка, вердикт)
create table if not exists quest_progress (
    id         uuid primary key default gen_random_uuid(),
    profile_id uuid references profiles(id) on delete cascade,
    quest_id   uuid references quests(id) on delete cascade,
    status     text not null default 'in_progress', -- in_progress | done
    attempts   integer not null default 0,          -- до 3 попыток (таблица 13)
    verdict    jsonb,
    updated_at timestamptz not null default now(),
    unique (profile_id, quest_id)
);

-- Платежи Stars (функции 25–29, волна 1: W1-11, W1-12)
create table if not exists payments (
    id                  uuid primary key default gen_random_uuid(),
    profile_id          uuid references profiles(id) on delete cascade,
    kind                text not null, -- subscription | onetime | gift
    stars_amount        integer not null,
    telegram_payment_id text,
    meta                jsonb not null default '{}'::jsonb,
    created_at          timestamptz not null default now()
);

-- События метрик (функция 35: панель метрик, воронка, D1/D7/D30)
create table if not exists metric_events (
    id         bigint generated always as identity primary key,
    profile_id uuid references profiles(id) on delete set null,
    name       text not null,
    props      jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists metric_events_name_idx on metric_events (name, created_at);
create index if not exists quest_progress_profile_idx on quest_progress (profile_id, status);
