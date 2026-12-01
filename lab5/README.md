# Лабораторная работа 5: тестирование API

Для CRUD API из lab4 добавлены unit-тесты сервиса с mock-репозиторием и integration-тесты HTTP-слоя с подменой Service через FastAPI DI. Проверяются обычные, граничные и ошибочные сценарии. Покрытие запускается через pytest-cov.

## Запуск тестов

```sh
docker compose up --build -d
docker compose run --rm --no-deps -e RUN_DB_TESTS=1 -v "$PWD/tests:/app/tests:ro" -v "$PWD/pytest.ini:/app/pytest.ini:ro" web python -m pytest
docker compose down
```

Тесты:
- `tests/test_service.py` — бизнес-логика, 4 unit-теста, `Mock`.
- `tests/test_api.py` — HTTP-маршруты с подменой Service.
- `tests/test_database.py` — CRUD и уникальность email с настоящим PostgreSQL в отдельной временной схеме. Без `RUN_DB_TESTS=1` тест пропускается.

## Запуск приложения

```sh
docker compose up --build -d
docker compose ps
curl -i http://localhost:8080/health
docker compose down
```

Результаты запусков находятся в `results/`. Эндпоинты: `GET /`, `GET /health`, `GET/POST /api/users`, `GET/PUT/DELETE /api/users/{id}`.

## Контрольные вопросы

- **Unit-тесты:** изолируют Service и используют mock Repository.
- **Integration-тесты:** проверяют HTTP-маршруты и валидацию FastAPI.
- **DI в тестах:** `app.dependency_overrides[get_service]` подставляет FakeService.
- **Граничные случаи:** `id=0`, отсутствующий пользователь, короткое имя и неверный email.
- **Покрытие:** pytest-cov показывает процент покрытия модулей `app`.
