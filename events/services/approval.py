from django.db import transaction

from ..constants import ApprovalStatus
from ..exceptions import InvalidTransition
from ..models import Event
from .. import selectors


@transaction.atomic
def approve_event(event_id: int) -> Event:
    """Approve a pending event and return it."""
    event = selectors.event_for_update(event_id)
    if event.approval_status != ApprovalStatus.PENDING:
        raise InvalidTransition(
            'This event is no longer awaiting approval.'
        )
    event.approval_status = ApprovalStatus.APPROVED
    event.save(update_fields=['approval_status'])
    return event


@transaction.atomic
def reject_event(event_id: int) -> Event:
    """Reject a pending event and return it."""
    event = selectors.event_for_update(event_id)
    if event.approval_status != ApprovalStatus.PENDING:
        raise InvalidTransition(
            'This event is no longer awaiting approval.'
        )
    event.approval_status = ApprovalStatus.REJECTED
    event.save(update_fields=['approval_status'])
    return event
