from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import OrganizerRequestForm, ProfileForm
from .models import OrganizerRequest,UserProfile
from django.db.models import Count
from events.models import Event,Registration, Category

from functools import wraps
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.shortcuts import get_object_or_404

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

# logged-in staff only 
def staff_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.warning(request, "You don't have permission to open the admin panel.")
            return redirect('home')
        return view(request, *args, **kwargs)
    return wrapper

@staff_required
def admin_overview(request):
    # people
    total_users = User.objects.count()
    organizers = UserProfile.objects.filter(role='organizer').count()
    students = total_users - organizers

    # events (status is a Python property, so count in Python) 
    events = list(Event.objects.select_related('organizer', 'category').annotate(
        taken=Count('registrations')
    ))
    upcoming = sum(1 for e in events if e.status in ('Upcoming', 'Ongoing'))

    # registrations 
    total_registrations = Registration.objects.count()
    attended = Registration.objects.filter(attended=True).count()

    pending = OrganizerRequest.objects.filter(
        status='pending'
    ).select_related('user').order_by('requested_at')

    popular = sorted(events, key=lambda e: e.taken, reverse=True)[:5]

    # category bars: width is relative to the biggest category
    categories = list(Category.objects.annotate(n=Count('events')).order_by('-n', 'name'))
    biggest = max([c.n for c in categories], default=0)
    for c in categories:
        c.width = round(c.n * 100 / biggest) if biggest else 0

    return render(request, 'accounts/admin_overview.html', {
        'stats': {
            'users': total_users,
            'students': students,
            'organizers': organizers,
            'events': len(events),
            'upcoming': upcoming,
            'registrations': total_registrations,
            'attended': attended,
        },
        'pending': pending,
        'popular': popular,
        'categories': categories,
        'recent_users': User.objects.select_related('profile').order_by('-date_joined')[:5],
    })


@staff_required
@require_POST
def organizer_request_review(request, request_id):
    action = request.POST.get('action')
    if action not in ('approve', 'reject'):
        messages.error(request, 'Unknown action.')
        return redirect('admin_overview')

    with transaction.atomic():
        # Lock the row so two admins can't review the same request at once
        req = get_object_or_404(
            OrganizerRequest.objects.select_for_update().select_related('user'),
            id=request_id
        )
        if req.status != 'pending':
            messages.info(request, f'That request was already {req.status}.')
            return redirect('admin_overview')

        if action == 'approve':
            profile, created = UserProfile.objects.get_or_create(user=req.user)
            profile.role = 'organizer'
            profile.save()
            req.status = 'approved'
        else:
            req.status = 'rejected'
        req.reviewed_at = timezone.now()
        req.save()

    messages.success(request, f'Request from {req.user.username} was {req.status}.')
    return redirect('admin_overview')


@staff_required
def admin_users(request):
    search = request.GET.get('search', '').strip()
    role = request.GET.get('role', '')

    users = User.objects.select_related('profile').annotate(
        reg_count=Count('registrations', distinct=True),
        event_count=Count('organized_events', distinct=True),
    ).order_by('-date_joined')

    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(profile__roll_number__icontains=search)
        )
    if role == 'organizer':
        users = users.filter(profile__role='organizer')
    elif role == 'student':
        users = users.exclude(profile__role='organizer').filter(is_staff=False)
    elif role == 'staff':
        users = users.filter(is_staff=True)

    page = Paginator(users, 15).get_page(request.GET.get('page'))
    return render(request, 'accounts/admin_users.html', {
        'page': page, 'search': search, 'role': role,
    })


@staff_required
@require_POST
def admin_user_role(request, user_id):
    target = get_object_or_404(User, id=user_id)
    new_role = request.POST.get('role')
    if new_role not in ('student', 'organizer'):
        messages.error(request, 'Unknown role.')
        return redirect('admin_users')

    profile, created = UserProfile.objects.get_or_create(user=target)
    profile.role = new_role
    profile.save()
    messages.success(request, f'{target.username} is now {profile.get_role_display().lower()}.')
    # go back to the same filtered page the admin was on
    next_url = request.POST.get('next', '')
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = 'admin_users'
    return redirect(next_url)
