"""Модели: площадки, мероприятия и брони."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from simple_history.models import HistoricalRecords


class Venue(models.Model):
    """Площадка, где проходят мероприятия."""
    name = models.CharField("название", max_length=200)
    address = models.CharField("адрес", max_length=255, blank=True)

    class Meta:
        ordering = ["name", "id"]
        verbose_name = "площадка"
        verbose_name_plural = "площадки"

    def __str__(self):
        return self.name


class EventQuerySet(models.QuerySet):
    """Сложные запросы к мероприятиям."""
    def cheap_at_venue(self, venue, max_price=500):
        """Бесплатные или недорогие мероприятия площадки, кроме отменённых."""
        return self.filter(
            (Q(price=0) | Q(price__lte=max_price)) & Q(venue=venue) & ~Q(cancelled=True)
        )

    def big_or_free_this_month(self, venue, min_limit=4):
        """С большим лимитом или бесплатные в этом месяце, кроме площадки."""
        today = timezone.localdate()
        return self.filter(
            (Q(ticket_limit__gte=min_limit) | Q(price=0))
            & Q(starts_on__year=today.year, starts_on__month=today.month)
            & ~Q(venue=venue)
        )


class Event(models.Model):
    """Мероприятие в каталоге."""
    title = models.CharField("название", max_length=200)
    description = models.TextField("описание", blank=True)
    venue = models.ForeignKey(
        Venue,
        on_delete=models.PROTECT,
        related_name="events",
        verbose_name="площадка",
    )
    ticket_limit = models.PositiveSmallIntegerField("лимит билетов на бронь")
    starts_on = models.DateField("дата проведения")
    price = models.DecimalField(
        "цена билета",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    cancelled = models.BooleanField("отменено", default=False)
    history = HistoricalRecords()

    objects = EventQuerySet.as_manager()

    class Meta:
        ordering = ["title", "id"]
        verbose_name = "мероприятие"
        verbose_name_plural = "мероприятия"
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=0), name="event_price_not_negative"
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.starts_on:%d.%m.%Y})"


class Booking(models.Model):
    """Бронь билетов пользователем."""
    event = models.ForeignKey(
        Event,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="мероприятие",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="владелец",
    )
    quantity = models.PositiveSmallIntegerField("количество билетов")
    created_at = models.DateTimeField("создано", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "бронирование"
        verbose_name_plural = "бронирования"

    def __str__(self):
        return f"{self.owner} — {self.event.title}, {self.quantity} шт."
