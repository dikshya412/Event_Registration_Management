from django.db import transaction
from django.contrib.auth.models import User
from django.utils import timezone

from ..constants import ApprovalStatus
from ..exceptions import (
    AlreadyRegistered,
    EventFull,
    EventNotFound,
    RegistrationClosed,
    StaffCannotRegister,
)
from ..models import Registration
from .. import selectors


@transaction.atomic
def register_for_event(user: User, event_id: int) -> Registration:
    """Register a user for an approved event."""
    if user.is_staff:
        raise StaffCannotRegister

    event = selectors.event_for_update(event_id)
    if event.approval_status != ApprovalStatus.APPROVED:
        raise EventNotFound

    if selectors.is_registered(user, event):
        raise AlreadyRegistered
    if timezone.now() >= event.registration_closes_at:
        raise RegistrationClosed
    if selectors.registration_count(event) >= event.capacity:
        raise EventFull

    return Registration.objects.create(student=user, event=event)


@transaction.atomic
def cancel_registration(
    user: User,
    registration_id: int,
) -> Registration:
    """Cancel a user's registration."""
    registration = selectors.registration_for_update(
        registration_id,
        user,
    )
    registration.delete()
    return registration
