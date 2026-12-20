"""
URL configuration for ERS project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from ERS.admin import configure_admin_login
from events.views import public as event_views
from events import admin_views

configure_admin_login()

urlpatterns = [
    path('', event_views.home, name='home'),
    path('admin-dashboard/', admin_views.admin_dashboard, name='admin_dashboard'),
    path(
        'admin-dashboard/events/<int:event_id>/approve/',
        admin_views.approve_event,
        name='approve_event'
    ),
    path(
        'admin-dashboard/events/<int:event_id>/reject/',
        admin_views.reject_event,
        name='reject_event'
    ),
    path(
        'admin-dashboard/organizer-requests/<int:request_id>/approve/',
        admin_views.approve_organizer_request,
        name='approve_organizer_request'
    ),
    path(
        'admin-dashboard/organizer-requests/<int:request_id>/reject/',
        admin_views.reject_organizer_request,
        name='reject_organizer_request'
    ),
    path('admin/', admin.site.urls),
    path('ckeditor5/', include('django_ckeditor_5.urls')),
    path('events/',include('events.urls')),
    path('accounts/',include('ERS.accounts.urls')),

]
