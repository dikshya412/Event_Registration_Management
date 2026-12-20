from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render

from ..exceptions import (
    AlreadyRegistered,
    EventFull,
    EventNotFound,
    RegistrationClosed,
    RegistrationNotFound,
    StaffCannotRegister,
)
from ..services import (
    cancel_registration as cancel_registration_service,
    register_for_event,
)
from .. import selectors


@login_required
def event_register(request, event_id):
    """Register the current student for an event."""
    if request.method != 'POST':
        return redirect('event_detail', event_id=event_id)

    try:
        register_for_event(request.user, event_id)
    except AlreadyRegistered:
        messages.info(
            request,
            'You are already registered for this event.',
        )
    except RegistrationClosed:
        messages.error(
            request,
            'Registration for this event is closed.',
        )
    except EventFull:
        messages.error(
            request,
            'Sorry, this event is full. No seats are left.',
        )
    except StaffCannotRegister:
        messages.error(
            request,
            'Staff users cannot register for events.',
        )
    except EventNotFound as exc:
        raise Http404 from exc
    else:
        messages.success(
            request,
            'You have successfully registered for this event!',
        )
    return redirect('event_detail', event_id=event_id)


@login_required
def my_registrations(request):
    """Render the current student's registrations."""
    return render(request, 'events/my_registrations.html', {
        'registrations': selectors.my_registrations(request.user),
    })


@login_required
def cancel_registration(request, registration_id):
    """Cancel the current student's registration."""
    if request.method != 'POST':
        return redirect('my_registrations')
    try:
        cancel_registration_service(request.user, registration_id)
    except RegistrationNotFound as exc:
        raise Http404 from exc
    messages.success(
        request,
        'Your event registration has been cancelled.',
    )
    return redirect('my_registrations')
