from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy

urlpatterns = [
    path('organizer-request/',views.organizer_request,name='organizer_request'),
    path('organizer-request/status/',views.organizer_request_status,name='organizer_request_status'),
    path('organizer/dashboard/',views.organizer_dashboard,name='organizer_dashboard'),
    path('admin-dashboard/',views.admin_dashboard,name='legacy_admin_dashboard'),
    path('admin-dashboard/organizer/<int:request_id>/approve/', views.approve_organizer, name='approve_organizer'),
    path('admin-dashboard/event/<int:event_id>/approve/', views.approve_event, name='approve_event'),
    path('profile/',views.profile,name='profile'),
    path('password/', auth_views.PasswordChangeView.as_view(
        template_name='accounts/password_change.html',
        success_url=reverse_lazy('profile'),
    ), name='password_change'),
]
