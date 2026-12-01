# Deribit Futures Tracker

Сервис для периодического сбора котировок фьючерсов BTC и ETH с биржи Deribit и предоставления исторических данных через REST API.

## Tech Stack

* **Backend:** Python 3.12, FastAPI, Uvicorn
* **Task Queue & Scheduler:** Celery + Celery Beat, RabbitMQ
* **Database & ORM:** PostgreSQL, SQLAlchemy 2.1 (asyncio + `asyncpg`), Alembic
* **Validation & Config:** Pydantic v2, `pydantic-settings`
* **Infrastructure:** Docker, Docker Compose, Nginx

## Project Structure

```text
.
├── App/                      # Исходный код приложения (монтируется в /application)
│   ├── alembic/              # Конфигурация и скрипты миграций БД
│   ├── alembic.ini           # Настройки Alembic
│   ├── api/                  # Эндпоинты FastAPI, зависимости и Pydantic-схемы
│   ├── checker/              # Воркер и расписание задач Celery
│   ├── models/               # ORM-модели SQLAlchemy
│   ├── repositories/         # Слой доступа к данным (Repository pattern)
│   ├── validation/           # Конфигурация приложения (BaseSettings)
│   ├── .env.example          # Шаблон переменных окружения приложения
│   └── main.py               # Единая точка входа (запуск api или checker)
└── docker/
    ├── nginx/                # Конфигурация reverse-proxy
    ├── python/               # Dockerfile и requirements.txt
    ├── .env.example          # Шаблон переменных окружения для Docker Compose
    ├── docker-compose.yaml   # Описание всех сервисов
    └── make_migration.sh     # Скрипт генерации и применения миграций
```

---

## Step-by-Step Setup

### 1. Clone the Repository
```bash
git clone <url-вашего-репозитория>
cd <папка-проекта>
```

### 2. Configure Environment Variables
Создайте рабочие `.env` файлы из шаблонов `.env.example` для приложения и Docker:

```bash
cp App/.env.example App/.env
cp docker/.env.example docker/.env
```

Откройте созданные файлы и при необходимости обновите пароли и параметры подключения. Для работы внутри Docker-сети убедитесь, что в `App/.env` указаны имена сервисов из `docker-compose.yaml` и асинхронный драйвер `asyncpg`:

```env
COMPOSE_PROJECT_NAME=cryptochecker

POSTGRESQL_USERNAME=user
POSTGRESQL_PASSWORD=pass
POSTGRESQL_POSTGRES_PASSWORD=pass
POSTGRESQL_DATABASE=db
POSTGRESQL_PORT=5432

RABBITMQ_ADMIN=admin
RABBITMQ_ADMIN_PASSWORD=admin
RABBITMQ_USER=user
RABBITMQ_PASSWORD=pass
RABBITMQ_VHOST=python_host
RABBITMQ_PORT=15672

NGINX_PORT=8081
```

```env
DATABASE_USER=user
DATABASE_PASSWORD=pass
DATABASE_NAME=db
DATABASE_PORT=5432
DATABASE_HOST=postgresql
DATABASE_DRIVER=postgresql
DATABASE_PACKAGE=asyncpg

RABBITMQ_USER=
RABBITMQ_PASSWORD=
RABBITMQ_VHOST=python_host
RABBITMQ_HOST=rabbit
RABBITMQ_PORT=5672

API_HOST=0.0.0.0
API_PORT=8042
```

### 3. Build Docker Images
Перейдите в директорию `docker/` и соберите образы:

```bash
cd docker
docker compose build
```

### 4. Start All Services
Поднимите контейнеры (они поднимутся один за другим согласно `depends_on`):

```bash
docker compose up -d
```

Порядок запуска контролируется автоматически:
1. Поднимаются `postgresql` и `rabbit`.
2. Отрабатывают сервисы `migrations` `rabbitmq_init`.
3. После того как rabbitmq_init завершил работу, запускаются воркеры `celery` (начинает опрашивать Deribit каждую минуту) и сервер `app` (FastAPI на порту `8042`).
4. После прохождения `healthcheck` на `/docs` запускается `nginx` (порт указывается в `NGINX_PORT`).

### 5. Verify Deployment

1. **Проверка статуса контейнеров:**
   ```bash
   docker compose ps
   ```
   Сервисы `postgresql`, `rabbit`, `celery`, `app` и `nginx` должны находиться в статусе `Up` (`app` — `healthy`).

2. **Проверка сбора данных в логах Celery:**
   ```bash
   docker compose logs -f celery
   ```

3. **Проверка API и документации Swagger:**
   * Интерактивная документация: `http://localhost/docs`
   * Тестовый запрос на получение истории тикера:
     ```bash
     curl "http://localhost/api/tickers?ticker=BTC-PERPETUAL&page=1&size=10"
     ```

---

## API Reference

### `GET /api/tickers`
Возвращает постраничный список котировок по выбранному инструменту.

**Query Parameters:**
* `ticker` *(required, string)* — название инструмента (например, `BTC-PERPETUAL`, `ETH-PERPETUAL`).
* `date_from` *(optional, datetime / timestamp)* — начало периода (автоматически приводится к `UTC`).
* `date_to` *(optional, datetime / timestamp)* — конец периода (автоматически приводится к `UTC`).
* `page` *(optional, int, default: `1`)* — номер страницы.
* `size` *(optional, int, default: `50`, max: `500`)* — количество записей на странице.

**Example Request:**
```bash
curl "http://localhost/api/tickers?ticker=BTC-PERPETUAL&date_from=2026-12-01T08:00:00Z&date_to=2026-12-01T12:00:00Z&page=1&size=20"
```

---

### `GET /api/tickers/last`
Возвращает цену самой последней (свежую) котировки по указанному инструменту. Если тикер не найден, возвращает `404 Not Found`.

**Query Parameters:**
* `ticker` *(required, string, min length: `1`)* — название инструмента (например, `BTC-PERPETUAL`).

**Example Request:**
```bash
curl "http://localhost/api/tickers/last?ticker=BTC-PERPETUAL"
```

---

## Development Cheatsheet

* **Создание и применение новой миграции после изменения моделей:**
  ```bash
  chmod +x docker/make_migration.sh   # выполнить один раз
  ./docker/make_migration.sh "описание_изменений"
  ```
* **Перезапуск сервисов после изменения кода в `App/`:**
  ```bash
  docker compose restart app celery
  ```
* **Остановка всех контейнеров:**
  ```bash
  docker compose stop
  ```
---

## Design Decisions

* **README.md** - данное README было написано с использованием искусственного интеллекта, а так же ИИ был использован для создания прототипов 
* **Два эндпоинта вместо трёх** - всё просто. Backend исходит из того, что Frontend должен отрисовывать приходящие данные, поэтому в эндпоинте на последнюю цену возвращается объект самого тикера, а получение цены валюты согласно дате уже обрабатывается эндпоинтом на получение всех сохранённых тикеров, в котором уже есть фильтрация. Тем не менее я добавил третий эндпоинт, добавил ответы и указал TODO, хотя по моему мнению это неправильно.
* **Контейнеры RabbitMQ и два отдельных контейнера Python на одной и той же кодобазе** - выбрал RabbitMQ вместо Redis чтобы на случай падения, данные не потерялись. А два контейнера банально удобней в работе - если Celery упал, я всё ещё могу получить какие-то данные.
* **Celery Beat без крона** - учитывая, что я использую FastApi для получения последней цены вместо Websockets, то скорость получения последней цены не так важна
* **Alembic** - решил сделать отдельный bash скрипт для удобства создания новых миграций. Скрипт успешно создаёт миграции и самостоятельно запускает контейнер в docker-compose
* **Index Price** - задание описано достаточно странно, поэтому я брал цены тикеров, т.к это будет корректным решением при получении цен (котировки могут различатся), а сохраняем мы только данные тикеров