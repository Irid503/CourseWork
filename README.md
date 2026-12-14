# Мероприятия в городе

Курсовая по Django, вариант 03. Каталог мероприятий и бронирование билетов через API.

Python 3.14, Django 5.2, Django REST framework 3.18.

## Запуск

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Админка: http://127.0.0.1:8000/admin/

Тесты:

```
python manage.py test
```

## API

```
GET /api/events/            список мероприятий
GET /api/events/{id}/       карточка мероприятия
GET /api/bookings/          мои брони
POST /api/bookings/         забронировать билеты
DELETE /api/bookings/{id}/  удалить свою бронь
```

Брони доступны только после входа: http://127.0.0.1:8000/api-auth/login/

## Примеры запросов

Войти как пользователь, у мероприятия 1 лимит 2 билета на бронь.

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
