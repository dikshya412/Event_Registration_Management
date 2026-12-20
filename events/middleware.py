from django.shortcuts import redirect
from django.urls import Resolver404, resolve


class StaffRedirectMiddleware:
    """Keep authenticated staff users inside the staff dashboard."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if user and user.is_authenticated and user.is_staff:
            path = request.path_info
            if not self._is_allowed(path):
                return redirect('admin_dashboard')

        return self.get_response(request)

    @staticmethod
    def _is_allowed(path: str) -> bool:
        if (
            path == '/admin-dashboard'
            or path.startswith('/admin-dashboard/')
            or path == '/admin'
            or path.startswith('/admin/')
            or path.startswith('/static/')
            or path.startswith('/media/')
        ):
            return True

        try:
            match = resolve(path)
        except Resolver404:
            return False

        return match.url_name in {'login', 'logout', 'event_detail'}
