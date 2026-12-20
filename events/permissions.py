from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

from ERS.accounts.models import UserRole


def is_staff_user(user) -> bool:
    """Return whether a user is authenticated and has staff access."""
    return bool(user.is_authenticated and user.is_staff)


def is_organizer_user(user) -> bool:
    """Return whether a user is authenticated with organizer role."""
    if not user.is_authenticated:
        return False
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.role == UserRole.ORGANIZER)


def staff_only(view_func):
    """Require Django staff access for a function-based view."""
    return user_passes_test(
        is_staff_user,
        login_url='admin:login',
    )(view_func)


def organizer_only(view_func):
    """Require organizer role while preserving the existing redirect behavior."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(
                request.get_full_path(),
                login_url='/events/login/',
            )
        if not is_organizer_user(request.user):
            messages.warning(
                request,
                'Only approved organizers can perform this action.',
            )
            return redirect('event_list')
        return view_func(request, *args, **kwargs)

    return _wrapped
