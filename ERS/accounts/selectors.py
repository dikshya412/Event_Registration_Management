from django.contrib.auth.models import User
from django.db.models import QuerySet

from .models import (
    OrganizerRequest,
    OrganizerRequestStatus,
    UserProfile,
)


def profile_for_user(user: User) -> UserProfile:
    """Return a user's profile, creating it when needed."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def has_pending_organizer_request(user: User) -> bool:
    """Return whether a user has a pending organizer request."""
    return OrganizerRequest.objects.filter(
        user=user,
        status=OrganizerRequestStatus.PENDING,
    ).exists()


def organizer_requests(user: User) -> QuerySet[OrganizerRequest]:
    """Return a user's organizer requests."""
    return OrganizerRequest.objects.filter(user=user).order_by(
        '-requested_at'
    )
