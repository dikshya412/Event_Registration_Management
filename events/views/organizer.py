from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render

from ..constants import EventStatus
from ..exceptions import (
    AttendanceUnavailable,
    EventOwnershipRequired,
)
from ..forms import EventForm
from ..permissions import organizer_only
from ..services import (
    create_event,
    delete_event,
    save_attendance,
    update_event,
)
from .. import selectors


@login_required
@organizer_only
def event_create(request):
    """Create an event for an organizer."""
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            create_event(request.user, form)
            messages.success(
                request,
                'Event submitted successfully and is awaiting administrator approval.',
            )
            return redirect('organizer_dashboard')
    else:
        form = EventForm()
    return render(request, 'events/event_form.html', {'form': form})


@login_required
@organizer_only
def event_update(request, event_id):
    """Update an organizer-owned event."""
    try:
        event = selectors.event_for_organizer(event_id, request.user)
    except EventOwnershipRequired:
        return HttpResponse('You are not allowed to edit this event.')

    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            update_event(event_id, request.user, form)
            return redirect('event_detail', event_id=event.id)
    else:
        form = EventForm(instance=event)
    return render(request, 'events/event_form.html', {
        'form': form,
        'event': event,
    })


@login_required
@organizer_only
def event_delete(request, event_id):
    """Delete an organizer-owned event."""
    try:
        event = selectors.event_for_organizer(event_id, request.user)
    except EventOwnershipRequired:
        return HttpResponse('You are not allowed to delete this event.')

    if request.method == 'POST':
        delete_event(event_id, request.user)
        return redirect('event_list')
    return render(request, 'events/event_confirm_delete.html', {
        'event': event,
    })


@login_required
@organizer_only
def event_attendees(request, event_id):
    """Render and update attendance for an organizer-owned event."""
    try:
        event, registrations = selectors.event_attendees(
            event_id,
            request.user,
        )
    except EventOwnershipRequired:
        return HttpResponse(
            'You are not allowed to view these registrations.'
        )

    can_mark = event.status in (
        EventStatus.ONGOING,
        EventStatus.COMPLETED,
    )
    if request.method == 'POST':
        if not can_mark:
            messages.error(
                request,
                'Attendance can only be recorded after the event has started.',
            )
            return redirect('event_attendees', event_id=event.id)

        attended_ids = [
            int(value)
            for value in request.POST.getlist('attended')
            if value.isdigit()
        ]
        try:
            save_attendance(event.id, request.user, attended_ids)
        except AttendanceUnavailable:
            messages.error(
                request,
                'Attendance can only be recorded after the event has started.',
            )
        else:
            messages.success(request, 'Attendance saved.')
        return redirect('event_attendees', event_id=event.id)

    return render(request, 'events/event_attendees.html', {
        'event': event,
        'registrations': registrations,
        'can_mark': can_mark,
        'attended_count': sum(
            1 for registration in registrations
            if registration.attended
        ),
    })
