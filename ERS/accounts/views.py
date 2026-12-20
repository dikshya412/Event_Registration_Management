from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import OrganizerRequestForm
from .models import UserRole
from . import selectors
from events.constants import EventStatus
from events import selectors as event_selectors

@login_required
def organizer_request(request):
    # only students can request orgainzer access
    profile = selectors.profile_for_user(request.user)
    if profile.role == UserRole.ORGANIZER:
        messages.info(request,"you are already an organizer.")
        return redirect('event_list')

    # prevent multiple pending requests
    pending_request = selectors.has_pending_organizer_request(
        request.user
    )

    if pending_request:
        messages.info(request,"you already have a pending organizer request.")
        return redirect('event_list')

    if request.method == 'POST':
        form = OrganizerRequestForm(request.POST)
        if form.is_valid():
            organizer_request = form.save(commit=False)  #creates model obj without saving it immediately
            # Assign the currently logged-in user
            organizer_request.user = request.user
            organizer_request.save()
            messages.success(
                request,
                "Your organizer request has been submitted successfully."
            )
            return redirect('event_list')
    else:
        form = OrganizerRequestForm()
    return render(request, 'accounts/organizer_request.html', {
        'form': form
    })

@login_required
def organizer_request_status(request):
    requests = selectors.organizer_requests(request.user)

    return render(request,'accounts/organizer_request_status.html',{
        'organizer_requests':requests
        })

@login_required
def organizer_dashboard(request):
    # 1. Permission check: only approved organizers allowed
    profile = selectors.profile_for_user(request.user)
    if profile.role != UserRole.ORGANIZER:
        messages.warning(
            request,
            "You don't have permission to access the organizer dashboard."
        )
        return redirect('event_list')
    # 2. Get only THIS organizer's events, with a registration count on each
    events = list(event_selectors.organizer_events(request.user))
    # 3. Calculate statistics
    total_events = len(events)

    upcoming_events = sum(
        1 for event in events if event.status == EventStatus.UPCOMING
    )

    completed_events = sum(
        1 for event in events if event.status == EventStatus.COMPLETED
    )

    total_registrations = event_selectors.organizer_registration_count(
        request.user
    )
    # 4. Show only the 5 newest events in the "Recent events" table
    recent_events = events[:5]

    # 5. Send everything to the template
    return render(request, 'accounts/organizer_dashboard.html', {
        'total_events': total_events,
        'upcoming_events': upcoming_events,
        'completed_events': completed_events,
        'total_registrations': total_registrations,
        'recent_events': recent_events,
    })