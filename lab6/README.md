# Лабораторная работа 6: аутентификация и БД

FastAPI и PostgreSQL: регистрация, сессии в HttpOnly cookie и CRUD собственного профиля. Основа — lab5.

## Запуск

```sh
cd lab6
docker compose up --build -d
docker compose ps
curl -i http://localhost:8080/health
docker compose run --rm --no-deps -e RUN_DB_TESTS=1 -v "$PWD/tests:/app/tests:ro" -v "$PWD/pytest.ini:/app/pytest.ini:ro" web python -m pytest
docker compose down
```

Сценарий (curl):

```sh
curl -i -X POST localhost:8080/api/auth/register -H 'Content-Type: application/json' -d '{"name":"Alice","email":"alice@example.com","password":"password123"}'
curl -i -c cookies.txt -X POST localhost:8080/api/auth/login -H 'Content-Type: application/json' -d '{"email":"alice@example.com","password":"password123"}'
curl -i -b cookies.txt localhost:8080/api/profile
curl -i -b cookies.txt -X PUT localhost:8080/api/profile -H 'Content-Type: application/json' -d '{"name":"Alice Smith","email":"alice@example.com"}'
curl -i -b cookies.txt -X POST localhost:8080/api/auth/logout
```

## Эндпоинты

- `GET /`, `GET /health` — информация и проверка процесса.
- `POST /api/auth/register` — регистрация; `POST /api/auth/login` — вход; `POST /api/auth/logout` — отзыв сессии.
- `GET`, `PUT`, `DELETE /api/profile` — чтение, изменение и удаление своего профиля.

Старый публичный CRUD `/api/users` отключён: он позволял менять чужие профили. Для локального HTTP cookie без Secure; за HTTPS установите `COOKIE_SECURE=true` в окружении web. Пароли Compose демонстрационные, не для production.

Миграции версий 1 и 2 запускаются при обращении к БД, учитываются в `schema_migrations`, выполняются транзакционно под advisory lock. При переносе таблицы lab5 старые записи сохраняются, но вход без пароля невозможен: восстановление пароля не реализовано. Повторный запуск миграций безопасен.

## Контрольные вопросы

- **Состояние пользователя:** случайный токен хранится в cookie, его SHA-256 — в таблице сессий; срок — сутки, logout отзывает токен.
- **Пароли:** scrypt с отдельной случайной солью; пароль не возвращается клиенту.
- **Параметризованные запросы:** значения передаются отдельно от SQL через `%s`, предотвращая SQL-инъекции.
- **Миграции:** версионируют изменения схемы; удаление пользователя каскадно удаляет его сессии.
- **Доступ к профилю:** определяется только проверенной сессией, а не идентификатором в запросе.

В `results/` — фактические результаты: Docker Compose, HTTP `/health` и pytest с PostgreSQL (7 тестов пройдены).
