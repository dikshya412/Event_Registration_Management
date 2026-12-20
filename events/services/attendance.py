from django.contrib.auth.models import User
from django.db import transaction

from ..constants import EventStatus
from ..exceptions import AttendanceUnavailable, EventOwnershipRequired
from ..models import Event
from .. import selectors


@transaction.atomic
def save_attendance(
    event_id: int,
    organizer: User,
    attended_ids: list[int],
) -> Event:
    """Save attendance for an organizer-owned event."""
    event = selectors.event_for_update(event_id)
    if event.organizer_id != organizer.id:
        raise EventOwnershipRequired
    if event.status not in (
        EventStatus.ONGOING,
        EventStatus.COMPLETED,
    ):
        raise AttendanceUnavailable

    registrations = selectors.attendance_registrations(event)
    attended_ids = set(attended_ids)
    registrations.filter(id__in=attended_ids).update(attended=True)
    registrations.exclude(id__in=attended_ids).update(attended=False)
    return event
