from django.db import transaction
from django.utils import timezone

from .models import (
    OrganizerRequest,
    OrganizerRequestStatus,
    UserProfile,
    UserRole,
)


def approve_organizer_request(
    organizer_request: OrganizerRequest,
) -> bool:
    """Approve a pending request and promote the user to organizer."""
    with transaction.atomic():
        request = OrganizerRequest.objects.select_for_update().select_related(
            'user'
        ).get(pk=organizer_request.pk)

        if request.status != OrganizerRequestStatus.PENDING:
            return False

        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.role = UserRole.ORGANIZER
        profile.save(update_fields=['role'])

        request.status = OrganizerRequestStatus.APPROVED
        request.reviewed_at = timezone.now()
        request.save(update_fields=['status', 'reviewed_at'])

    return True


def reject_organizer_request(
    organizer_request: OrganizerRequest,
) -> bool:
    """Reject a pending organizer request."""
    with transaction.atomic():
        request = OrganizerRequest.objects.select_for_update().get(
            pk=organizer_request.pk
        )

        if request.status != OrganizerRequestStatus.PENDING:
            return False

        request.status = OrganizerRequestStatus.REJECTED
        request.reviewed_at = timezone.now()
        request.save(update_fields=['status', 'reviewed_at'])

    return True
