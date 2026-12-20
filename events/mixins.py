from django.contrib.auth.mixins import UserPassesTestMixin

from .permissions import is_organizer_user, is_staff_user


class StaffRequiredMixin(UserPassesTestMixin):
    """Require staff access for a class-based view."""
    login_url = 'admin:login'

    def test_func(self) -> bool:
        return is_staff_user(self.request.user)


class OrganizerRequiredMixin(UserPassesTestMixin):
    """Require organizer role for a class-based view."""
    login_url = '/events/login/'

    def test_func(self) -> bool:
        return is_organizer_user(self.request.user)
