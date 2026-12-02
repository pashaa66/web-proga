# Лабораторная работа 7: транзакции и оптимизация запросов

FastAPI/PostgreSQL на базе lab6. Добавлены транзакционные обновления, блокировка строки `FOR UPDATE`, индексы для сессий и поиска email, а также единый JOIN при проверке сессии.

## Запуск

```sh
cd lab7
docker compose up --build -d
docker compose ps
curl -i http://localhost:8080/health
docker compose run --rm --no-deps -e RUN_DB_TESTS=1 web python -m pytest
docker compose down
```

## Проверка

```sh
curl -i -X POST localhost:8080/api/auth/register -H 'Content-Type: application/json' -d '{"name":"Alice","email":"alice@example.com","password":"password123"}'
curl -i -c cookies.txt -X POST localhost:8080/api/auth/login -H 'Content-Type: application/json' -d '{"email":"alice@example.com","password":"password123"}'
curl -i -b cookies.txt localhost:8080/api/profile
```

## Эндпоинты

`GET /`, `GET /health`; `POST /api/auth/register`, `/login`, `/logout`; `GET`, `PUT`, `DELETE /api/profile`; `PATCH /api/profile/name` с `{"expected_name":"Alice","name":"Bob"}` возвращает 409 при устаревшем имени.

## Контрольные вопросы

- **Транзакции:** миграции и обновление профиля выполняются атомарно; при ошибке соединение откатывается.
- **Конкурентные изменения:** PATCH блокирует строку `SELECT ... FOR UPDATE` и сравнивает ожидаемое имя; конфликт возвращает 409. Обычный PUT сохраняет семантику последней записи.
- **Индексы:** `sessions_user_expires_idx` ускоряет выборку активных сессий пользователя, `users_email_lower_idx` — регистронезависимый поиск email.
- **N+1:** профиль и сессия выбираются одним JOIN-запросом, дополнительных запросов на пользователя нет.
- **Медленные запросы:** план проверяется через `EXPLAIN (ANALYZE, BUFFERS)` в PostgreSQL; индексы создаются миграцией 3.

Фактические результаты запусков находятся в `results/`.
