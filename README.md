# Мероприятия в городе

Курсовая по Django, вариант 03. Каталог мероприятий и бронирование билетов через API.

Python 3.14, Django 5.2, Django REST framework 3.18.

## Запуск локально

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata demo
python manage.py runserver
```

`loaddata demo` загружает демо-данные из events/fixtures/demo.json. Тестовые пользователи, у всех пароль `password`:

```
anna     посетитель
boris    посетитель
manager  сотрудник, в админке может работать с площадками, мероприятиями и бронями
```

Админка: http://127.0.0.1:8000/admin/. История изменений: «Мероприятия» → «Джазовый концерт» → «История», в демо-данных цена менялась с 1200 на 1500. Полный доступ, включая пользователей, у суперпользователя: `python manage.py createsuperuser`.

Выгрузки в Excel: в админке открыть «Мероприятия» (афиша будущих мероприятий) или «Бронирования» (список гостей), нажать «Экспорт», выбрать xlsx. Фильтры списка учитываются в файле.

Тесты:

```
python manage.py test
```

Проверка кода линтером, настройки в .pylintrc:

```
pylint events config
```

Проверяются папки events (приложение) и config (настройки проекта). Миграции исключены, они создаются Django автоматически. manage.py тоже служебный и в команду не входит.

## Запуск в Docker

```
docker build -t events .
docker run -d --name events -p 8000:8000 events
docker exec events python manage.py migrate
docker exec events python manage.py loaddata demo
docker exec -it events python manage.py createsuperuser
```

Сайт открывается на http://127.0.0.1:8000/, пользователи и адреса те же, что при локальном запуске. Тесты и линтер в контейнере:

```
docker exec events python manage.py test
docker exec events pylint events config
```

База лежит внутри контейнера. `docker rm -f events` останавливает и удаляет его вместе с данными.

## API

```
GET /api/events/                        список мероприятий
GET /api/events/{id}/                   карточка мероприятия
GET /api/events/upcoming/               будущие мероприятия без отмены
POST /api/events/                       добавить мероприятие, только сотрудник
POST /api/events/{id}/create-bookings/  забронировать билеты на это мероприятие
GET /api/venues/{id}/events/            мероприятия одной площадки
GET /api/bookings/                      мои брони
GET /api/bookings/?event={id}           мои брони на одно мероприятие
POST /api/bookings/                     забронировать билеты
DELETE /api/bookings/{id}/              удалить свою бронь
```

Фильтры и поиск по названию, можно сочетать через &:

```
GET /api/events/?venue=2
GET /api/events/?date=2027-01-20
GET /api/events/?price_max=500
GET /api/events/?cancelled=false
GET /api/events/?min_limit=2
GET /api/events/?search=концерт
```

Брони доступны только после входа: http://127.0.0.1:8000/api-auth/login/?next=/api/bookings/

## Примеры запросов

Войти как anna. У мероприятия 1 «Джазовый концерт» лимит 2 билета на бронь.

```
POST /api/bookings/
{"event": 1, "quantity": 2}
```

Ответ 201, бронь создана.

```
POST /api/bookings/
{"event": 1, "quantity": 3}
```

Ответ 400: {"quantity": ["Лимит билетов на одну бронь: 2."]}

Мероприятие 13 «Фестиваль уличной еды» отменено:

```
POST /api/bookings/
{"event": 13, "quantity": 1}
```

Ответ 400: {"event": ["Мероприятие отменено, бронировать билеты нельзя."]}

Бронь через мероприятие, event берётся из адреса, проверки те же:

```
POST /api/events/7/create-bookings/
{"quantity": 2}
```

Ответ 201, в ответе "event": 7 и "owner" текущего пользователя.

Отрицательная цена, войти как manager:

```
POST /api/events/
{"title": "Органный вечер", "venue": 1, "ticket_limit": 4, "starts_on": "2027-02-10", "price": "-100"}
```

Ответ 400: {"price": ["Убедитесь, что это значение больше либо равно 0."]}. С ценой 800 мероприятие создаётся, ответ 201. Гость и посетитель получают 403.

## Сложные запросы с Q

В `python manage.py shell`:

```python
from events.models import Event
Event.objects.cheap_at_venue(2)
Event.objects.big_or_free_this_month(1)
```

Первый: бесплатные или до 500 ₽ мероприятия площадки 2, кроме отменённых. Второй: мероприятия текущего месяца с лимитом от 4 билетов или бесплатные, кроме площадки 1.
