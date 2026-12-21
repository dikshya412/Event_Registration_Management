from django.db import transaction
from django.utils import timezone

from .models import OrganizerRequest, UserProfile


@transaction.atomic
def approve_organizer_request(request_id):
    organizer_request = OrganizerRequest.objects.select_for_update().get(
        pk=request_id
    )
    if organizer_request.status != 'pending':
        return False

    profile, _ = UserProfile.objects.get_or_create(user=organizer_request.user)
    profile.role = 'organizer'
    profile.save(update_fields=['role'])

    organizer_request.status = 'approved'
    organizer_request.reviewed_at = timezone.now()
    organizer_request.save(update_fields=['status', 'reviewed_at'])
    return True
