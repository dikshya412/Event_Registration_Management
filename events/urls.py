from django.urls import path
from .views import public, student, organizer

urlpatterns = [
    path('', public.event_list, name='event_list'),
    path('register/', public.register, name='register'),
    path('login/', public.user_login, name='login'),
    path('logout/', public.user_logout, name='logout'),
    path('create/', organizer.event_create, name='event_create'),
    path('<int:event_id>/edit/', organizer.event_update, name='event_update'),
    path('<int:event_id>/delete/', organizer.event_delete, name='event_delete'),
    path(
        'event/<int:event_id>/register/',
        student.event_register,
        name='event_register',
    ),
    path('<int:event_id>/', public.event_detail, name='event_detail'),
    path(
        'my-registrations/',
        student.my_registrations,
        name='my_registrations',
    ),
    path(
        'registration/<int:registration_id>/cancel/',
        student.cancel_registration,
        name='cancel_registration',
    ),
    path(
        'event/<int:event_id>/attendees/',
        organizer.event_attendees,
        name='event_attendees',
    ),
]
