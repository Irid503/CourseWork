"""Настройки приложения мероприятий."""

from django.apps import AppConfig


class EventsConfig(AppConfig):
    """Приложение events."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'events'
    verbose_name = 'Мероприятия в городе'
