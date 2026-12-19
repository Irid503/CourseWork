"""Представления API."""

from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.response import Response

from .models import Booking, Event
from .serializers import BookingSerializer, EventSerializer


class EventFilter(filters.FilterSet):
    """Фильтры каталога мероприятий."""
    venue = filters.NumberFilter(field_name="venue")
    date = filters.DateFilter(field_name="starts_on")
    price_max = filters.NumberFilter(field_name="price", lookup_expr="lte")
    cancelled = filters.BooleanFilter(field_name="cancelled")
    min_limit = filters.NumberFilter(field_name="ticket_limit", lookup_expr="gte")

    class Meta:
        model = Event
        fields = ["venue", "date", "price_max", "cancelled", "min_limit"]


class EventViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """Каталог мероприятий, добавлять их может только сотрудник с правом."""
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    filter_backends = [filters.DjangoFilterBackend, SearchFilter]
    filterset_class = EventFilter
    search_fields = ["title"]

    def get_permissions(self):
        if self.action == "create":
            return [permissions.DjangoModelPermissions()]
        return super().get_permissions()

    @action(methods=["get"], detail=False)
    def upcoming(self, request):
        """Будущие мероприятия без отмены."""
        events = self.get_queryset().filter(
            starts_on__gte=timezone.localdate(), cancelled=False
        )
        page = self.paginate_queryset(events)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(
        methods=["post"],
        detail=True,
        url_path="create-bookings",
        serializer_class=BookingSerializer,
        permission_classes=[permissions.IsAuthenticated],
    )
    def create_bookings(self, request, pk=None):
        """Бронь на мероприятие из адреса."""
        event = get_object_or_404(Event, pk=pk)
        serializer = self.get_serializer(data={**request.data, "event": event.pk})
        serializer.is_valid(raise_exception=True)
        serializer.save(owner=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class VenueEventList(generics.ListAPIView):
    """Мероприятия площадки, id площадки берётся из адреса."""
    serializer_class = EventSerializer

    def get_queryset(self):
        return Event.objects.filter(venue_id=self.kwargs["venue_id"])


class BookingViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Брони текущего пользователя."""
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Booking.objects.filter(owner=self.request.user)
        event = self.request.query_params.get("event")
        if event and event.isdigit():
            queryset = queryset.filter(event_id=event)
        return queryset

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
