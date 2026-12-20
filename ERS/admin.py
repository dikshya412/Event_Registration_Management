from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views.decorators.cache import never_cache


class StaffAwareAdminLoginView(LoginView):
    """Send authenticated staff users to the CampusConnect dashboard."""

    def get_success_url(self) -> str:
        if self.request.user.is_staff:
            return reverse('admin_dashboard')
        return super().get_success_url()


@login_not_required
@never_cache
def staff_aware_admin_login(request, extra_context=None):
    """Render Django admin login with staff-aware success redirect."""
    dashboard_url = reverse('admin_dashboard')

    if request.method == 'GET' and admin.site.has_permission(request):
        return HttpResponseRedirect(dashboard_url)

    context = {
        **admin.site.each_context(request),
        'title': 'Log in',
        'subtitle': None,
        'app_path': request.get_full_path(),
        'username': request.user.get_username(),
        REDIRECT_FIELD_NAME: dashboard_url,
    }
    context.update(extra_context or {})

    request.current_app = admin.site.name
    return StaffAwareAdminLoginView.as_view(
        extra_context=context,
        authentication_form=(
            admin.site.login_form or AdminAuthenticationForm
        ),
        template_name=admin.site.login_template or 'admin/login.html',
    )(request)


def configure_admin_login() -> None:
    """Use the staff-aware login handler for Django admin."""
    admin.site.login = staff_aware_admin_login
