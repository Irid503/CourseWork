from django_filters import rest_framework as filters
from rest_framework import mixins, permissions, viewsets
from rest_framework.filters import SearchFilter

from .models import Booking, Event
from .serializers import BookingSerializer, EventSerializer


class EventFilter(filters.FilterSet):
    venue = filters.NumberFilter(field_name="venue")
    date = filters.DateFilter(field_name="starts_on")
    price_max = filters.NumberFilter(field_name="price", lookup_expr="lte")
    cancelled = filters.BooleanFilter(field_name="cancelled")
    min_limit = filters.NumberFilter(field_name="ticket_limit", lookup_expr="gte")

    class Meta:
        model = Event
        fields = ["venue", "date", "price_max", "cancelled", "min_limit"]


class EventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    filter_backends = [filters.DjangoFilterBackend, SearchFilter]
    filterset_class = EventFilter
    search_fields = ["title"]


class BookingViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
