"""Админка: мероприятия, площадки, брони и выгрузки в Excel."""

from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone
from import_export import fields, resources, widgets
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from simple_history.admin import SimpleHistoryAdmin

from .models import Booking, Event, Venue


class EventResource(resources.ModelResource):
    """Колонки выгрузки афиши мероприятий."""
    id = fields.Field(attribute="id", column_name="№", widget=widgets.IntegerWidget())
    title = fields.Field(attribute="title", column_name="Мероприятие")
    venue = fields.Field(column_name="Площадка")
    starts_on = fields.Field(column_name="Дата")
    price = fields.Field(column_name="Цена, ₽")
    ticket_limit = fields.Field(
        attribute="ticket_limit",
        column_name="Билетов на одну бронь",
        widget=widgets.IntegerWidget(),
    )

    class Meta:
        """Модель и порядок колонок."""
        model = Event
        fields = ["id", "title", "venue", "starts_on", "price", "ticket_limit"]

    def dehydrate_venue(self, event):
        """Название площадки вместо id."""
        return event.venue.name

    def dehydrate_starts_on(self, event):
        """Дата в виде ДД.ММ.ГГГГ."""
        return event.starts_on.strftime("%d.%m.%Y")

    def dehydrate_price(self, event):
        """Цена числом или «бесплатно»."""
        return "бесплатно" if event.price == 0 else int(event.price)


class BookingResource(resources.ModelResource):
    """Колонки выгрузки списка гостей."""
    id = fields.Field(attribute="id", column_name="№ брони", widget=widgets.IntegerWidget())
    event = fields.Field(attribute="event__title", column_name="Мероприятие")
    starts_on = fields.Field(column_name="Дата")
    venue = fields.Field(attribute="event__venue__name", column_name="Площадка")
    owner = fields.Field(column_name="Посетитель")
    quantity = fields.Field(
        attribute="quantity", column_name="Билетов", widget=widgets.IntegerWidget()
    )
    created_at = fields.Field(column_name="Забронировано")

    class Meta:
        """Модель и порядок колонок."""
        model = Booking
        fields = ["id", "event", "starts_on", "venue", "owner", "quantity", "created_at"]

    def dehydrate_starts_on(self, booking):
        """Дата мероприятия в виде ДД.ММ.ГГГГ."""
        return booking.event.starts_on.strftime("%d.%m.%Y")

    def dehydrate_owner(self, booking):
        """Имя посетителя вместо id."""
        return booking.owner.get_full_name() or booking.owner.username

    def dehydrate_created_at(self, booking):
        """Время брони по Москве."""
        return timezone.localtime(booking.created_at).strftime("%d.%m.%Y %H:%M")


class BookingInline(admin.TabularInline):
    """Брони внутри карточки мероприятия."""
    model = Booking
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    """Площадки с поиском по названию."""
    list_display = ["name", "address"]
    search_fields = ["name"]


@admin.register(Event)
class EventAdmin(ExportMixin, SimpleHistoryAdmin):
    """Мероприятия: таблица, поиск, фильтры, брони, история и выгрузка."""
    resource_classes = [EventResource]
    export_formats = [XLSX]
    list_display = [
        "title",
        "venue",
        "starts_on",
        "price",
        "ticket_limit",
        "cancelled",
        "booked_tickets",
    ]
    list_filter = ["venue", "cancelled", "starts_on"]
    search_fields = ["title"]
    fieldsets = [
        ("Основное", {"fields": ["title", "venue", "description"]}),
        ("Билеты", {"fields": ["starts_on", "price", "ticket_limit", "cancelled"]}),
    ]
    inlines = [BookingInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(booked=Sum("bookings__quantity"))

    @admin.display(description="забронировано билетов", ordering="booked")
    def booked_tickets(self, event):
        """Сколько билетов уже забронировано."""
        return event.booked or 0

    def get_export_queryset(self, request):
        queryset = super().get_export_queryset(request)
        return (
            queryset.filter(starts_on__gte=timezone.localdate(), cancelled=False)
            .select_related("venue")
            .order_by("starts_on", "id")
        )


@admin.register(Booking)
class BookingAdmin(ExportMixin, admin.ModelAdmin):
    """Брони с выгрузкой списка гостей."""
    resource_classes = [BookingResource]
    export_formats = [XLSX]
    list_display = ["event", "owner", "quantity", "created_at"]
    list_filter = ["event"]

    def get_export_queryset(self, request):
        queryset = super().get_export_queryset(request)
        return (
            queryset.filter(event__starts_on__gte=timezone.localdate(), event__cancelled=False)
            .select_related("event__venue", "owner")
            .order_by("event__starts_on", "event__title", "created_at")
        )
