"""Тесты API броней."""

from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase

from .models import Booking, Event, Venue


class BookingApiTests(APITestCase):
    """Создание и список броней."""
    def setUp(self):
        self.anna = get_user_model().objects.create_user(username="anna")
        self.boris = get_user_model().objects.create_user(username="boris")
        venue = Venue.objects.create(name="Дом музыки")
        self.event = Event.objects.create(
            title="Джазовый концерт",
            venue=venue,
            ticket_limit=1,
            starts_on=date(2030, 9, 1),
            price="500.00",
        )

    def test_create_booking(self):
        """Вошедший пользователь создаёт бронь."""
        self.client.force_authenticate(user=self.anna)
        response = self.client.post(
            "/api/bookings/", {"event": self.event.pk, "quantity": 1}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(Booking.objects.get().owner, self.anna)

    def test_zero_quantity(self):
        """Ноль билетов даёт 400, один билет проходит."""
        self.client.force_authenticate(user=self.anna)
        payload = {"event": self.event.pk, "quantity": 0}
        bad = self.client.post("/api/bookings/", payload, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("quantity", bad.data)
        self.assertEqual(Booking.objects.count(), 0)

        payload["quantity"] = 1
        ok = self.client.post("/api/bookings/", payload, format="json")
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(Booking.objects.get().quantity, 1)

    def test_create_without_login(self):
        """Без входа бронь не создаётся."""
        response = self.client.post(
            "/api/bookings/", {"event": self.event.pk, "quantity": 1}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Booking.objects.count(), 0)

    def test_list_only_own_bookings(self):
        """В списке только свои брони."""
        own = Booking.objects.create(event=self.event, owner=self.anna, quantity=1)
        Booking.objects.create(event=self.event, owner=self.boris, quantity=1)
        self.client.force_authenticate(user=self.anna)
        response = self.client.get("/api/bookings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data["results"]], [own.pk])
        self.assertEqual(Booking.objects.count(), 2)


class BookingRulesTests(APITestCase):
    """Правила брони на обоих адресах создания."""

    def setUp(self):
        self.anna = get_user_model().objects.create_user(username="anna")
        venue = Venue.objects.create(name="Дом музыки")
        self.event = Event.objects.create(
            title="Джазовый концерт",
            venue=venue,
            ticket_limit=2,
            starts_on=date(2030, 9, 1),
            price="1500.00",
        )
        self.cancelled = Event.objects.create(
            title="Вечер романсов",
            venue=venue,
            ticket_limit=2,
            starts_on=date(2030, 9, 2),
            price="1000.00",
            cancelled=True,
        )

    def test_over_limit(self):
        """Больше лимита нельзя ни одним из способов."""
        self.client.force_authenticate(user=self.anna)
        bad = self.client.post(
            "/api/bookings/", {"event": self.event.pk, "quantity": 3}, format="json"
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("quantity", bad.data)
        bad = self.client.post(
            f"/api/events/{self.event.pk}/create-bookings/", {"quantity": 3}, format="json"
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("quantity", bad.data)
        self.assertEqual(Booking.objects.count(), 0)

    def test_cancelled_event(self):
        """На отменённое мероприятие бронь не создаётся."""
        self.client.force_authenticate(user=self.anna)
        bad = self.client.post(
            "/api/bookings/", {"event": self.cancelled.pk, "quantity": 1}, format="json"
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("event", bad.data)
        self.assertEqual(Booking.objects.count(), 0)

    def test_create_bookings_action(self):
        """Мероприятие берётся из адреса, владелец из входа."""
        self.client.force_authenticate(user=self.anna)
        response = self.client.post(
            f"/api/events/{self.event.pk}/create-bookings/",
            {"event": self.cancelled.pk, "quantity": 2},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        booking = Booking.objects.get()
        self.assertEqual(booking.event, self.event)
        self.assertEqual(booking.owner, self.anna)

    def test_action_without_login(self):
        """Без входа действие недоступно."""
        response = self.client.post(
            f"/api/events/{self.event.pk}/create-bookings/", {"quantity": 1}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Booking.objects.count(), 0)


class EventApiTests(APITestCase):
    """Создание мероприятий сотрудником и фильтры."""

    def setUp(self):
        self.manager = get_user_model().objects.create_user(username="manager", is_staff=True)
        self.manager.user_permissions.add(Permission.objects.get(codename="add_event"))
        self.anna = get_user_model().objects.create_user(username="anna")
        self.hall = Venue.objects.create(name="Дом музыки")
        self.park = Venue.objects.create(name="Парк Горького")
        self.payload = {
            "title": "Органный вечер",
            "venue": self.hall.pk,
            "ticket_limit": 4,
            "starts_on": "2030-09-01",
            "price": "900.00",
        }

    def test_staff_creates_event(self):
        """Сотрудник создаёт мероприятие, отрицательная цена даёт 400."""
        self.client.force_authenticate(user=self.manager)
        ok = self.client.post("/api/events/", self.payload, format="json")
        self.assertEqual(ok.status_code, 201)
        bad = self.client.post("/api/events/", {**self.payload, "price": "-100"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("price", bad.data)
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(str(Event.objects.get().price), "900.00")

    def test_visitor_cannot_create_event(self):
        """Посетитель и гость не создают мероприятия."""
        self.assertEqual(self.client.post("/api/events/", self.payload).status_code, 403)
        self.client.force_authenticate(user=self.anna)
        self.assertEqual(self.client.post("/api/events/", self.payload).status_code, 403)
        self.assertEqual(Event.objects.count(), 0)

    def test_price_constraint(self):
        """База не пускает отрицательную цену в обход проверок."""
        event = Event.objects.create(
            title="Рок-концерт", venue=self.park, ticket_limit=4,
            starts_on=date(2030, 9, 1), price="2500.00",
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Event.objects.filter(pk=event.pk).update(price=-1)

    def test_venue_path_and_event_param(self):
        """Фильтры по аргументу пути и по параметру запроса."""
        concert = Event.objects.create(
            title="Рок-концерт", venue=self.park, ticket_limit=4,
            starts_on=date(2030, 9, 1), price="2500.00",
        )
        organ = Event.objects.create(
            title="Органный вечер", venue=self.hall, ticket_limit=4,
            starts_on=date(2030, 9, 1), price="900.00",
        )
        response = self.client.get(f"/api/venues/{self.park.pk}/events/")
        self.assertEqual([item["id"] for item in response.data["results"]], [concert.pk])
        Booking.objects.create(event=concert, owner=self.anna, quantity=1)
        own = Booking.objects.create(event=organ, owner=self.anna, quantity=2)
        self.client.force_authenticate(user=self.anna)
        response = self.client.get(f"/api/bookings/?event={organ.pk}")
        self.assertEqual([item["id"] for item in response.data["results"]], [own.pk])
