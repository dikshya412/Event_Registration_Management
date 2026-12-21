from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.shortcuts import render,redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.models import User
from .forms import OrganizerRequestForm, ProfileForm
from .models import OrganizerRequest,UserProfile
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from events.models import Event,Registration
from .services import approve_organizer_request

KATHMANDU = ZoneInfo('Asia/Kathmandu')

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

@staff_member_required
def admin_dashboard(request):
    pending_requests = OrganizerRequest.objects.filter(
        status='pending'
    ).select_related('user').order_by('requested_at')
    pending_events = Event.objects.filter(
        approval_status='pending'
    ).select_related('organizer').order_by('date', 'time')

    approved_events = Event.objects.filter(approval_status='approved')
    event_status_counts = {'Upcoming': 0, 'Ongoing': 0, 'Completed': 0}
    with timezone.override(KATHMANDU):
        for event in approved_events:
            if event.status in event_status_counts:
                event_status_counts[event.status] += 1

    category_rows = Registration.objects.values(
        'event__category__name'
    ).annotate(
        total=Count('id')
    ).order_by('event__category__name')

    today = timezone.localdate(timezone=KATHMANDU)
    first_day = today - timedelta(days=29)
    range_start = timezone.make_aware(
        datetime.combine(first_day, time.min),
        KATHMANDU,
    )
    range_end = timezone.make_aware(
        datetime.combine(today + timedelta(days=1), time.min),
        KATHMANDU,
    )
    daily_rows = Registration.objects.filter(
        registered_at__gte=range_start,
        registered_at__lt=range_end,
    ).annotate(
        day=TruncDate('registered_at', tzinfo=KATHMANDU)
    ).values(
        'day'
    ).annotate(
        total=Count('id')
    )
    registrations_by_day = {
        row['day']: row['total'] for row in daily_rows
    }
    chart_days = [first_day + timedelta(days=offset) for offset in range(30)]

    top_events = Event.objects.annotate(
        registration_count=Count('registrations')
    ).filter(
        registration_count__gt=0
    ).order_by('-registration_count', 'title')[:5]

    # Keep the legacy account dashboard URL working for existing bookmarks.
    recent_events = Event.objects.select_related('organizer').annotate(
        registration_count=Count('registrations')
    ).order_by('-created_at')[:5]
    pending_request_count = pending_requests.count()

    return render(request, 'events/admin_dashboard.html', {
        'total_events': Event.objects.count(),
        'total_registrations': Registration.objects.count(),
        'upcoming_events': event_status_counts['Upcoming'],
        'ongoing_events': event_status_counts['Ongoing'],
        'completed_events': event_status_counts['Completed'],
        'pending_events_count': pending_events.count(),
        'pending_requests': pending_request_count,
        'pending_events': pending_events[:5],
        'recent_requests': pending_requests[:5],
        'recent_events': recent_events,
        'total_users': User.objects.count(),
        'category_chart_labels': [
            row['event__category__name'] or 'Uncategorized'
            for row in category_rows
        ],
        'category_chart_data': [row['total'] for row in category_rows],
        'daily_chart_labels': [
            f'{day.strftime("%b")} {day.day}' for day in chart_days
        ],
        'daily_chart_data': [registrations_by_day.get(day, 0) for day in chart_days],
        'recent_registration_count': sum(registrations_by_day.values()),
        'top_event_labels': [event.title for event in top_events],
        'top_event_data': [event.registration_count for event in top_events],
        'today': today,
    })


@staff_member_required
@require_POST
def approve_organizer(request, request_id):
    organizer_request = get_object_or_404(
        OrganizerRequest,
        pk=request_id,
        status='pending',
    )
    if approve_organizer_request(organizer_request.pk):
        messages.success(request, 'Organizer request approved.')
    else:
        messages.info(request, 'This organizer request was already reviewed.')
    return redirect('admin_dashboard')


@staff_member_required
@require_POST
def approve_event(request, event_id):
    event = get_object_or_404(
        Event,
        pk=event_id,
        approval_status='pending',
    )
    event.approval_status = 'approved'
    event.save(update_fields=['approval_status'])
    messages.success(request, 'Event approved.')
    return redirect('admin_dashboard')

@login_required
def profile(request):
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)

    if request.method == 'POST':
        form = ProfileForm(request.POST, user=user)
        if form.is_valid():
            data = form.cleaned_data
            user.first_name = data['first_name']
            user.last_name = data['last_name']
            user.email = data['email']
            user.save()
            profile.phone = data['phone']
            profile.roll_number = data['roll_number']
            profile.save()
            messages.success(request, 'Your profile was updated.')
            return redirect('profile')
    else:
        form = ProfileForm(user=user, initial={
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'phone': profile.phone,
            'roll_number': profile.roll_number,
        })

    registrations = Registration.objects.filter(student=user).select_related('event')
    stats = {
        'registered': registrations.count(),
        'attended': registrations.filter(attended=True).count(),
        'upcoming': sum(1 for r in registrations if r.event.status in ('Upcoming', 'Ongoing')),
    }
    if profile.role == 'organizer':
        mine = Event.objects.filter(organizer=user)
        stats['events_created'] = mine.count()
        stats['audience'] = Registration.objects.filter(event__organizer=user).count()

    return render(request, 'accounts/profile.html', {
        'form': form,
        'profile': profile,
        'stats': stats,
        'latest_request': user.organizer_requests.order_by('-requested_at').first(),
    })


