from django.urls import path
from . import views

urlpatterns = [
    path('organizer-request/',views.organizer_request,name='organizer_request'),
    path('organizer-request/status/',views.organizer_request_status,name='organizer_request_status'),
]
