# 📱 Социальная сеть - FastAPI проект

Полнофункциональная социальная сеть с постами, комментариями, лайками и системой подписок. Асинхронный API на **FastAPI** с аутентификацией JWT, загрузкой файлов и ролевой системой.

---

## ✨ Ключевые особенности

### 👥 Система пользователей
- ✅ Регистрация и авторизация (JWT токены)
- ✅ Ролевая система (USER, ADMIN)
- ✅ Загрузка аватарок
- ✅ Профиль с биографией
- ✅ Поиск пользователей
- ✅ Система подписок (follow/unfollow)
- ✅ Блокировка пользователей (админ)

### 📝 Посты
- ✅ Создание, редактирование, удаление постов
- ✅ Загрузка фото к постам (JPEG, PNG, GIF, WEBP)
- ✅ Поиск по заголовку и содержимому
- ✅ Общая лента всех постов
- ✅ Личная лента (только от подписанных)
- ✅ Сортировка по времени

### ❤️ Взаимодействие
- ✅ Лайки на посты
- ✅ Просмотр списка лайков
- ✅ Комментарии к постам
- ✅ Редактирование и удаление комментариев

### 🔐 Администрирование
- ✅ Блокировка/разблокировка пользователей
- ✅ Удаление чужих постов
- ✅ Удаление чужих комментариев
- ✅ Список всех пользователей с фильтрацией

---

## 🛠️ Технологический стек

### Backend
- **FastAPI** - быстрый асинхронный веб-фреймворк
- **SQLAlchemy 2.0** - ORM в асинхронном режиме
- **Pydantic** - валидация данных и сериализация
- **python-jose** - создание и проверка JWT токенов
- **passlib + bcrypt** - безопасное хеширование паролей

### База данных
- **SQLite** + **aiosqlite** - асинхронная работа с БД

### Файлы и изображения
- **aiofiles** - асинхронная работа с файлами
- **Pillow** - обработка изображений

---

## 📁 Структура проекта

```
my_blog/
├── app/
│   ├── main.py                  # Точка входа (создание app, lifespan, подключение роутеров)
│   ├── config.py                # Настройки (SECRET_KEY из .env)
│   ├── database.py              # Асинхронное подключение к SQLite
│   ├── auth.py                  # JWT функции (create_access_token, verify)
│   │
│   ├── Models/
│   │   └── models.py            # SQLAlchemy модели (User, Post, Comment)
│   │
│   ├── Schemas/
│   │   └── schemas.py           # Pydantic схемы для валидации
│   │
│   └── routers/
│       ├── __init__.py
│       ├── auth.py              # POST /api/auth/register, /login
│       ├── users.py             # GET, PATCH, DELETE /api/users/*
│       ├── posts.py             # CRUD операции с постами + лайки
│       ├── comments.py          # CRUD операции с комментариями
│       └── admin.py             # /admin/users/* (блокировка и список)
│
├── static/
│   ├── avatars/                 # Загруженные аватарки (создается при запуске)
│   ├── posts/                   # Загруженные фото для постов
│   ├── index.html               # Фронтенд (для демонстрации)
│   ├── app.js
│   └── styles.css
│
├── .env                         # Переменные окружения (SECRET_KEY, ALGORITHM)
├── requirements.txt             # Зависимости проекта
├── README.md                    # Этот файл
└── social_network.db            # База данных (создается при первом запуске)
```

---

## 🚀 Установка и запуск

### Требования
- Python 3.9+
- pip

### 1. Клонирование и подготовка

```bash
git clone <repository>
cd my_blog

# Создайте виртуальное окружение
python -m venv .venv

# Активируйте его
source .venv/bin/activate  # Linux/Mac
# или
.venv\Scripts\activate  # Windows
```

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 3. Настройка окружения

Создайте файл `.env` в корне проекта:

```env
SECRET_KEY=your-super-secret-key-here-change-this
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 4. Запуск сервера

```bash
uvicorn app.main:app --reload
```

Сервер будет доступен по адресу: **http://127.0.0.1:8000**

### 5. Документация API

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc
- **OpenAPI JSON**: http://127.0.0.1:8000/openapi.json

---

## 📚 API Endpoints

### 🔐 Авторизация (`/api/auth`)

| Метод | Endpoint | Описание |
|-------|----------|---------|
| `POST` | `/api/auth/register` | Регистрация нового пользователя |
| `POST` | `/api/auth/login` | Вход (получить JWT токен) |

**Пример регистрации:**
```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "maria",
    "email": "maria@example.com",
    "password": "securepass123"
  }'
```

**Пример входа:**
```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=maria&password=securepass123"
```

Ответ содержит **access_token** - используйте его во всех защищённых запросах:
```
Authorization: Bearer <your_token_here>
```

---

### 👤 Пользователи (`/api/users`)

| Метод | Endpoint | Описание | Требует авторизацию |
|-------|----------|---------|-----|
| `GET` | `/api/users?search=maria` | Поиск пользователей | ❌ |
| `GET` | `/api/users/me` | Мой профиль | ✅ |
| `GET` | `/api/users/{user_id}` | Профиль пользователя | ✅ |
| `PATCH` | `/api/users/me` | Редактировать профиль | ✅ |
| `PATCH` | `/api/users/me/password` | Смена пароля | ✅ |
| `POST` | `/api/users/me/avatar` | Загрузить аватарку | ✅ |
| `DELETE` | `/api/users/me` | Удалить аккаунт | ✅ |
| `POST` | `/api/users/{user_id}/follow` | Подписаться | ✅ |
| `DELETE` | `/api/users/{user_id}/follow` | Отписаться | ✅ |
| `GET` | `/api/users/{user_id}/followers` | Список подписчиков | ❌ |
| `GET` | `/api/users/{user_id}/following` | Список подписок | ❌ |

---

### 📝 Посты (`/api/posts`)

| Метод | Endpoint | Описание | Требует авторизацию |
|-------|----------|---------|-----|
| `POST` | `/api/posts` | Создать пост | ✅ |
| `GET` | `/api/posts` | Лента постов (с поиском) | ❌ |
| `GET` | `/api/posts/feed` | Лента от подписанных | ✅ |
| `GET` | `/api/posts/{post_id}` | Один пост | ❌ |
| `PUT` | `/api/posts/{post_id}` | Редактировать пост | ✅ |
| `DELETE` | `/api/posts/{post_id}` | Удалить пост | ✅ |
| `POST` | `/api/posts/{post_id}/image` | Загрузить фото | ✅ |
| `POST` | `/api/posts/{post_id}/like` | Поставить/убрать лайк | ✅ |
| `GET` | `/api/posts/{post_id}/likes` | Список лайков | ❌ |

**Параметры поиска:**
- `search` - поиск по заголовку и содержимому
- `skip` - пропустить N постов (для пагинации)
- `limit` - максимум постов в ответе (макс 100)

---

### 💬 Комментарии

| Метод | Endpoint | Описание | Требует авторизацию |
|-------|----------|---------|-----|
| `POST` | `/api/posts/{post_id}/comments` | Добавить комментарий | ✅ |
| `GET` | `/api/posts/{post_id}/comments` | Комментарии поста | ❌ |
| `PUT` | `/api/comments/{comment_id}` | Редактировать комментарий | ✅ |
| `DELETE` | `/api/comments/{comment_id}` | Удалить комментарий | ✅ |

---

### 🛡️ Администрирование (`/admin/users`)

| Метод | Endpoint | Описание | Требует |
|-------|----------|---------|--------|
| `PATCH` | `/admin/users/{user_id}/block` | Заблокировать пользователя | ADMIN |
| `PATCH` | `/admin/users/{user_id}/unblock` | Разблокировать | ADMIN |
| `GET` | `/admin/users` | Список пользователей | ADMIN |

**Параметры фильтрации:**
- `blocked_only=true` - только заблокированные
- `blocked_only=false` - только активные
- `skip`, `limit` - пагинация

---

## 🗄️ Модели данных

### User (Пользователь)

```python
{
  "id": 1,
  "username": "maria",
  "email": "maria@example.com",
  "role": "user",  # или "admin"
  "avatar_url": "/static/avatars/avatar_1_abc123.jpg",
  "bio": "Люблю Python и FastAPI",
  "created_at": "2026-02-25T10:30:00",
  "posts_count": 5,           # На профиле
  "followers_count": 42,      # На профиле
  "following_count": 10,      # На профиле
  "is_following": false       # На профиле других пользователей
}
```

### Post (Пост)

```python
{
  "id": 1,
  "title": "Мой первый пост",
  "content": "Это очень интересный пост...",
  "image_url": "/static/posts/post_1_xyz789.jpg",
  "author_id": 1,
  "author": { ... },  # Вложенный User
  "created_at": "2026-02-25T10:30:00",
  "updated_at": "2026-02-25T10:30:00",
  "likes_count": 15,
  "is_liked": false  # Для текущего пользователя
}
```

### Comment (Комментарий)

```python
{
  "id": 1,
  "content": "Отличный пост!",
  "author_id": 2,
  "author": { ... },  # Вложенный User
  "post_id": 1,
  "created_at": "2026-02-25T10:35:00"
}
```

---

## 🔒 Безопасность

### JWT Токены
- Токены содержат username пользователя (в поле `sub`)
- Время жизни: 30 минут (настраивается в `.env`)
- Используется алгоритм **HS256**

### Пароли
- Пароли хешируются с помощью **bcrypt**
- Использует "соль" для каждого пароля
- Данные никогда не передаются в открытом виде

### Загруженные файлы
- Максимум 5 МБ на файл
- Разрешённые форматы: JPEG, PNG, GIF, WEBP
- Файлы сохраняются с уникальными именами

---

## 📋 Примеры использования

### 1. Полный цикл: Регистрация → Создание поста → Лайк

```bash
# 1. Регистрируемся
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"john","email":"john@example.com","password":"pass123"}'

# 2. Входим и получаем токен
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john&password=pass123"
# Ответ: {"access_token": "eyJhbGc...", "token_type": "bearer"}

# 3. Создаем пост (используем токен)
curl -X POST "http://localhost:8000/api/posts" \
  -H "Authorization: Bearer eyJhbGc..." \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Привет мир!",
    "content": "Это мой первый пост"
  }'

# 4. Даём лайк посту (ID 1)
curl -X POST "http://localhost:8000/api/posts/1/like" \
  -H "Authorization: Bearer eyJhbGc..."
```

### 2. Подписка на пользователя

```bash
# Подписаться на пользователя ID 2
curl -X POST "http://localhost:8000/api/users/2/follow" \
  -H "Authorization: Bearer eyJhbGc..."

# Просмотреть его подписчиков
curl "http://localhost:8000/api/users/2/followers"

# Получить его подписки
curl "http://localhost:8000/api/users/2/following"
```

### 3. Загрузка аватарки

```bash
curl -X POST "http://localhost:8000/api/users/me/avatar" \
  -H "Authorization: Bearer eyJhbGc..." \
  -F "file=@path/to/avatar.jpg"
```

---

## 🐛 Решение проблем

### Ошибка: "SQLSTATE[HY000] [14] unable to open database file"
Создайте папку `static` вручную:
```bash
mkdir -p static/avatars static/posts
```

### Ошибка: "ModuleNotFoundError: No module named 'aiofiles'"
Установите зависимости:
```bash
pip install -r requirements.txt
```

### Токен истёк
Получите новый токен через `/api/auth/login`

### 403 Forbidden при операциях
Проверьте:
- Вы ли автор поста/комментария?
- Есть ли у вас права администратора?
- Не заблокирован ли ваш аккаунт?

---

## 🚧 Планы развития

- [ ] Уведомления (когда кто-то лайкнул ваш пост)
- [ ] Прямые сообщения между пользователями
- [ ] Хэштеги и тренды
- [ ] Пересообщения постов
- [ ] Истории (сторис)
- [ ] WebSocket для real-time обновлений
- [ ] Сохранённые посты
- [ ] Система рекомендаций
- [ ] Темизация (светлая/тёмная)

---

## 📝 Лицензия

MIT License - свободно используйте в своих проектах

---

## 👨‍💻 Автор

Разработано как учебный проект по FastAPI и асинхронному программированию на Python.

**Контакты:**
- GitHub: (ссылка на репозиторий)
- Email: (ваша почта)

---

## 💡 Основные концепции

### Асинхронность
Все операции с БД выполняются асинхронно, что позволяет обрабатывать множество запросов одновременно без блокировки.

### JWT токены
При каждом запросе токен проверяется и определяется, кто делает запрос, без обращения к БД каждый раз.

### Ролевая система
Разные пользователи имеют разные права доступа (USER может редактировать только свои посты, ADMIN может удалять чужие).

### Каскадное удаление
При удалении пользователя/поста все связанные данные (комментарии, лайки) удаляются автоматически.

---

**Спасибо за использование!** 🚀
