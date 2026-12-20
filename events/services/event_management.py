from typing import Any

from django.contrib.auth.models import User
from django.db import transaction

from ..exceptions import EventOwnershipRequired
from ..models import Event
from .. import selectors


def create_event(organizer: User, form: Any) -> Event:
    """Create a pending event for an organizer."""
    event = form.save(commit=False)
    event.organizer = organizer
    event.save()
    return event


@transaction.atomic
def update_event(
    event_id: int,
    organizer: User,
    form: Any,
) -> Event:
    """Update an organizer-owned event."""
    event = selectors.event_for_organizer(event_id, organizer)
    if form.instance.pk != event.pk:
        raise EventOwnershipRequired
    return form.save()


@transaction.atomic
def delete_event(event_id: int, organizer: User) -> None:
    """Delete an organizer-owned event."""
    event = selectors.event_for_organizer(event_id, organizer)
    event.delete()
