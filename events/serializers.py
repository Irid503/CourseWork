from rest_framework import serializers

from .models import Booking, Event


class EventSerializer(serializers.ModelSerializer):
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
    class Meta:
        model = Booking
        fields = ["id", "event", "owner", "quantity", "created_at"]
        read_only_fields = ["owner", "created_at"]
