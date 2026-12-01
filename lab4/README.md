# Лабораторная работа 4: разделение слоёв

FastAPI CRUD API пользователей с архитектурой Handler → Service → Repository. Repository работает с PostgreSQL через psycopg, зависимости подключаются через FastAPI `Depends`, настройки берутся из переменных окружения.

## Запуск

```sh
docker compose up --build -d
docker compose ps
curl -i http://localhost:8080/health
curl -i -X POST http://localhost:8080/api/users -H "Content-Type: application/json" -d '{"name":"Alice","email":"alice@example.com"}'
curl -i http://localhost:8080/api/users
docker compose down
```

Документация: http://localhost:8080/docs. Реальные результаты находятся в `results/`.

## Слои и эндпоинты

- Handler: HTTP-маршруты и преобразование ответа (`app/main.py`).
- Service: бизнес-правила и ошибки (`app/service.py`).
- Repository: SQL и транзакции (`app/repository.py`).
- `GET /api/users`, `POST /api/users`, `GET/PUT/DELETE /api/users/{id}`.
- `GET /health`, `GET /`.

## Контрольные вопросы

- **Зачем разделять слои?** Каждый слой имеет одну ответственность и проще тестируется.
- **Что даёт DI?** Зависимости создаются отдельно и могут заменяться в тестах.
- **Где конфигурация?** В `app/config.py`, значения переопределяются env-переменными.
- **Где бизнес-логика?** В `UserService`; SQL не смешан с HTTP-кодом.
- **Как обеспечивается целостность?** Уникальный индекс PostgreSQL на `email` и обработка `UniqueViolation`.
