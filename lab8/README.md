# Лабораторная работа 8: Nginx и безопасность

FastAPI-приложение из lab7 за Nginx reverse proxy. Nginx раздаёт статику, перенаправляет HTTP на HTTPS, завершает TLS и добавляет security headers. SQL-запросы используют параметризацию, доступ к профилю защищён сессионной cookie, CORS ограничен.

## Запуск

```powershell
cd lab8
powershell -ExecutionPolicy Bypass -File .\nginx\generate-cert.ps1
docker compose up --build -d
docker compose ps
curl.exe -k -i https://localhost:8443/health
curl.exe -k -i https://localhost:8443/static/security.txt
docker compose run --rm --no-deps -e RUN_DB_TESTS=1 web python -m pytest
docker compose down
```

HTTP на `http://localhost:8080` возвращает redirect на HTTPS. Сертификат самоподписанный, поэтому в curl нужен `-k`.

## Эндпоинты

`GET /`, `GET /health`; `POST /api/auth/register`, `/login`, `/logout`; `GET`, `PUT`, `DELETE /api/profile`; `PATCH /api/profile/name`.

## Безопасность

- Nginx: TLS 1.2/1.3, reverse proxy, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`.
- Статика доступна только через `/static/` и не проходит в FastAPI.
- Все SQL-параметры передаются через `%s`; пользовательская строка не склеивается с SQL.
- Профиль требует действующую HttpOnly-сессию; операции используют `current_user`.
- CORS разрешает только `https://localhost:8443`, credential-запросы включены.

Фактические результаты находятся в `results/`.
