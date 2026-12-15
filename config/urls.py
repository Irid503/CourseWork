"""Адреса проекта."""

from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from events.views import BookingViewSet, EventViewSet, VenueEventList

router = DefaultRouter()
router.register("events", EventViewSet)
router.register("bookings", BookingViewSet, basename="booking")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/venues/<int:venue_id>/events/', VenueEventList.as_view()),
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
]
