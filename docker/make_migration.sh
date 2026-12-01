#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

MESSAGE="$1"
if [ -z "$MESSAGE" ]; then
    read -rp "Введите описание миграции (например, add_price_column): " MESSAGE
fi

if [ -z "$MESSAGE" ]; then
    echo "Ошибка: описание миграции не может быть пустым."
    exit 1
fi

echo "1/2. Генерация миграции: '$MESSAGE'..."
docker compose run --rm --user "$(id -u):$(id -g)" migrations \
    alembic revision --autogenerate -m "$MESSAGE"

echo "2/2. Применение миграции (upgrade head)..."
docker compose up migrations

echo "Готово!"
