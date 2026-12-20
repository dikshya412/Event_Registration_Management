from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from ERS.accounts.services import (
    approve_organizer_request as approve_request,
    reject_organizer_request as reject_request,
)

from ..exceptions import EventNotFound, InvalidTransition
from ..permissions import staff_only
from ..services import (
    approve_event as approve_event_service,
    reject_event as reject_event_service,
)
from .. import selectors


@staff_only
@require_POST
def approve_event(request, event_id):
    """Approve a pending event."""
    try:
        event = approve_event_service(event_id)
    except EventNotFound as exc:
        raise Http404 from exc
    except InvalidTransition as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f'{event.title} was approved.')
    return redirect('admin_dashboard')


@staff_only
@require_POST
def reject_event(request, event_id):
    """Reject a pending event."""
    try:
        event = reject_event_service(event_id)
    except EventNotFound as exc:
        raise Http404 from exc
    except InvalidTransition as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f'{event.title} was rejected.')
    return redirect('admin_dashboard')


@staff_only
@require_POST
def approve_organizer_request(request, request_id):
    """Approve an organizer request."""
    organizer_request = selectors.organizer_request(request_id)
    if approve_request(organizer_request):
        messages.success(
            request,
            f'{organizer_request.user.username} is now an organizer.',
        )
    else:
        messages.error(
            request,
            'This organizer request is no longer pending.',
        )
    return redirect('admin_dashboard')


@staff_only
@require_POST
def reject_organizer_request(request, request_id):
    """Reject an organizer request."""
    organizer_request = selectors.organizer_request(request_id)
    if reject_request(organizer_request):
        messages.success(
            request,
            f'{organizer_request.user.username}\'s request was rejected.',
        )
    else:
        messages.error(
            request,
            'This organizer request is no longer pending.',
        )
    return redirect('admin_dashboard')
