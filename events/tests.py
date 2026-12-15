"""Тесты API броней."""

from datetime import date

from django.contrib.auth import get_user_model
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
