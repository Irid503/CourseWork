from django.contrib import admin
from django.db.models import Sum
from import_export import resources
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from simple_history.admin import SimpleHistoryAdmin

from .models import Booking, Event, Venue


class EventResource(resources.ModelResource):
    class Meta:
        model = Event
        fields = ["id", "title", "venue", "starts_on", "price", "cancelled"]
        export_order = ["id", "title", "venue", "starts_on", "price", "cancelled"]

    def dehydrate_venue(self, event):
        return event.venue.name

    def dehydrate_cancelled(self, event):
        return "да" if event.cancelled else "нет"


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ["name", "address"]
    search_fields = ["name"]


@admin.register(Event)
class EventAdmin(ExportMixin, SimpleHistoryAdmin):
    resource_classes = [EventResource]
    export_formats = [XLSX]
    list_display = ["title", "venue", "starts_on", "price", "ticket_limit", "cancelled", "booked_tickets"]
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
        return event.booked or 0

    def get_export_queryset(self, request):
        queryset = super().get_export_queryset(request)
        return queryset.select_related("venue").order_by("starts_on", "id")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["event", "owner", "quantity", "created_at"]
    list_filter = ["event"]
