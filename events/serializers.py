"""Сериализаторы API."""

from rest_framework import serializers

from .models import Booking, Event


class EventSerializer(serializers.ModelSerializer):
    """Мероприятие в каталоге."""
    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "venue",
            "ticket_limit",
            "starts_on",
            "price",
            "cancelled",
        ]


class BookingSerializer(serializers.ModelSerializer):
    """Бронь с проверкой лимита и отмены."""
    quantity = serializers.IntegerField(min_value=1)

    class Meta:
        model = Booking
        fields = ["id", "event", "owner", "quantity", "created_at"]
        read_only_fields = ["owner", "created_at"]

    def validate(self, attrs):
        if attrs["event"].cancelled:
            raise serializers.ValidationError(
                {"event": "Мероприятие отменено, бронировать билеты нельзя."}
            )
        limit = attrs["event"].ticket_limit
        if attrs["quantity"] > limit:
            raise serializers.ValidationError(
                {"quantity": f"Лимит билетов на одну бронь: {limit}."}
            )
        return attrs
