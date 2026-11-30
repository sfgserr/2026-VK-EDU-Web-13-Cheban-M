# Forum

Учебный сервис вопросов и ответов на Django и PostgreSQL.

## Запуск через Docker Compose

Создайте `.env.docker` из примера, если файла ещё нет.

```bash
cp .env.example .env.docker
# В .env.docker задайте DB_PASSWORD, DJANGO_SECRET_KEY, CENTRIFUGO_API_KEY
# и CENTRIFUGO_TOKEN_SECRET. Для каждого ключа можно выполнить openssl rand -hex 32.
docker compose --env-file .env.docker up --build
```

Миграции применяются при запуске. Forum доступен через nginx на <http://localhost/>.
Gunicorn запускает Django с двумя воркерами. Письма для проверки доступны
в MailDev на <http://localhost:1080/>.
Чтобы проверить обновления, откройте один вопрос в двух вкладках и добавьте ответ в одной из них.

```bash
docker compose --env-file .env.docker exec web python manage.py createsuperuser
docker compose --env-file .env.docker exec web python manage.py fill_db 100
```

Данные PostgreSQL и загруженные файлы хранятся в отдельных томах.
nginx отдаёт собранную статику из `/static/` и по URL с расширением,
а аватары — из `/uploads/`. Тестовый файл доступен на <http://localhost/sample.html>.

Отдельное приложение без Django на <http://localhost:8081/> показывает GET- и POST-параметры:

```bash
curl --data 'word=hello&word=world' 'http://localhost:8081/?q=forum'
```

Чтобы проверить `proxy_cache`, откройте маршрут `/benchmark/dynamic-cached/`
через nginx дважды с новым параметром запроса. В заголовке `X-Cache` будет
сначала `MISS`, затем `HIT`. Маршрут `/benchmark/dynamic/` работает без кэша.

```bash
curl -sI 'http://localhost/benchmark/dynamic-cached/?check=1'
curl -sI 'http://localhost/benchmark/dynamic-cached/?check=1'
```

Для нагрузочных замеров установите `wrk` и после запуска сервисов выполните `sh benchmarks/run.sh`.
Методика и результаты пяти измерений приведены в [отчёте ДЗ6](benchmarks/README.md).

## Локальный запуск

Для локального запуска Django и Celery нужен Python 3.9+. Остальные сервисы
можно запустить через Docker. Создайте `.env.local` из примера, если файла ещё нет.

```bash
cp .env.example .env.local
# Задайте пароль БД, секретный ключ Django и оба ключа Centrifugo.
# Для локального runserver задайте PUBLIC_SITE_URL=http://localhost:8000.
docker compose --env-file .env.local up -d db redis centrifugo maildev
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

В двух отдельных терминалах с активным виртуальным окружением запустите:

```bash
celery -A application worker --loglevel=info --concurrency=2
celery -A application beat --loglevel=info
```

Если PostgreSQL уже установлен локально, можно создать БД и пользователя вручную
и указать параметры подключения в `.env.local`. Админка доступна по `/admin/`.
Отдельное WSGI-приложение можно запустить локально командой
`gunicorn --workers 2 --threads 2 --bind 127.0.0.1:8081 wsgi_demo:application`.
Настройки локального запуска читаются из `.env.local`; другой файл можно указать через `ENV_FILE`.
`.env.local` и `.env.docker` не коммитятся, образец настроек — `.env.example`.

## Тестовые данные

```bash
python manage.py fill_db 100
```

Команда добавляет `ratio` пользователей и тегов, `ratio * 10` вопросов,
`ratio * 100` ответов и `ratio * 200` оценок. Используются Faker и пакетные
`bulk_create` / `bulk_update`. Повторный запуск добавляет новый набор данных.
Минимальный ratio — 2: с одним пользователем недостаточно уникальных пар
«пользователь — вопрос/ответ» для 200 оценок. Пароли сгенерированных пользователей отключены.

Для полного объёма:

```bash
python manage.py fill_db 10001
```

Это 10 001 пользователь, 100 010 вопросов, 1 000 100 ответов,
10 001 тег и 2 000 200 оценок. Команда также поддерживает `ratio=10000`.

## Страницы

| URL | Страница |
|-----|----------|
| `/` | Новые вопросы |
| `/hot/` | Лучшие вопросы |
| `/tag/<тег>/` | Вопросы по тегу |
| `/question/<id>/` | Вопрос с ответами |
| `/ask/` | Задать вопрос |
| `/login/` | Вход |
| `/logout/` | Выход (POST) |
| `/signup/` | Регистрация |
| `/profile/` | Настройки профиля |
| `/admin/` | Админка |

Для публикации, голосования и редактирования профиля нужен аккаунт.
Автор вопроса может отметить один ответ как правильный.
В профиле можно загрузить JPG или PNG размером до 2 МБ. Аватары хранятся в `MEDIA_ROOT`.
Пагинация — `?page=2`. Некорректная страница не вызывает ошибку;
несуществующий вопрос или тег возвращает 404. Пустые списки показывают сообщение.
Django Debug Toolbar подключается только при `DJANGO_DEBUG=1` (локальные адреса).
Статическая вёрстка ДЗ1 сохранена в `public/`.

## Проверка

```bash
python manage.py check
python manage.py test questions
```

Для тестов пользователь PostgreSQL должен иметь право создавать тестовую базу.
