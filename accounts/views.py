from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import OrganizerRequestForm
from .models import OrganizerRequest,UserProfile
from django.db.models import Count
from events.models import Event,Registration

@login_required
def organizer_request(request):
    # only students can request orgainzer access
    profile, created = UserProfile.objects.get_or_create(
        user = request.user
    )
    if profile.role == 'organizer':
        messages.info(request,"you are already an organizer.")
        return redirect('event_list')

    # prevent multiple pending requests
    pending_request = OrganizerRequest.objects.filter(
        user=request.user,
        status = 'pending'
    ).exists()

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
    requests = OrganizerRequest.objects.filter(
        user = request.user
    ).order_by('-requested_at')

    return render(request,'accounts/organizer_request_status.html',{
        'organizer_requests':requests
        })

@login_required
def organizer_dashboard(request):
    # 1. Permission check: only approved organizers allowed
    profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )
    if profile.role != 'organizer':
        messages.warning(
            request,
            "You don't have permission to access the organizer dashboard."
        )
        return redirect('event_list')
    # 2. Get only THIS organizer's events, with a registration count on each
    events = list(
        Event.objects.filter(
            organizer=request.user
        ).annotate(
            registration_count=Count('registrations')
        ).order_by('-created_at')
    )
    # 3. Calculate statistics
    total_events = len(events)

    upcoming_events = sum(
        1 for event in events if event.status == 'Upcoming'
    )

    completed_events = sum(
        1 for event in events if event.status == 'Completed'
    )

    total_registrations = Registration.objects.filter(
        event__organizer=request.user
    ).count()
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