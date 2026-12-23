from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy

urlpatterns = [
    path('organizer-request/',views.organizer_request,name='organizer_request'),
    path('organizer-request/status/',views.organizer_request_status,name='organizer_request_status'),
    path('organizer/dashboard/',views.organizer_dashboard,name='organizer_dashboard'),
    path('manage/', views.admin_overview, name='admin_overview'),
    path('manage/users/', views.admin_users, name='admin_users'),
    path('manage/users/<int:user_id>/role/', views.admin_user_role, name='admin_user_role'),
    path('manage/requests/<int:request_id>/review/', views.organizer_request_review, name='organizer_request_review'),
    path('profile/',views.profile,name='profile'),
    path('password/', auth_views.PasswordChangeView.as_view(
        template_name='accounts/password_change.html',
        success_url=reverse_lazy('profile'),
    ), name='password_change'),
]
