from django.contrib import admin
from import_export import resources
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX

from .models import Event


class EventResource(resources.ModelResource):
    class Meta:
        model = Event
        fields = ["id", "title", "venue", "starts_on", "price", "cancelled"]
        export_order = ["id", "title", "venue", "starts_on", "price", "cancelled"]

    def dehydrate_venue(self, event):
        return event.venue.name

    def dehydrate_cancelled(self, event):
        return "да" if event.cancelled else "нет"


@admin.register(Event)
class EventAdmin(ExportMixin, admin.ModelAdmin):
    resource_classes = [EventResource]
    export_formats = [XLSX]

    def get_export_queryset(self, request):
        queryset = super().get_export_queryset(request)
        return queryset.select_related("venue").order_by("starts_on", "id")
