import datetime

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from ..constants import (
    EventAvailability,
    EventListStatus,
    EventSort,
)
from ..forms import RegisterForm
from .. import selectors


def home(request):
    """Render the public homepage."""
    events = selectors.public_home_events()
    return render(request, 'events/home.html', {
        'coming_next': events[:3],
        'upcoming_events': events[:6],
        'upcoming_total': len(events),
        'categories': selectors.public_categories(),
    })


def event_list(request):
    """Render filtered public events."""
    search = request.GET.get('search', '').strip()
    category_filter = request.GET.get('category', '')
    status_filter = request.GET.get('status', EventListStatus.UPCOMING)
    availability = request.GET.get('availability', '')
    date_from_value = request.GET.get('date_from', '')
    date_to_value = request.GET.get('date_to', '')
    sort = request.GET.get('sort', EventSort.SOONEST)

    if status_filter not in EventListStatus.values:
        status_filter = EventListStatus.UPCOMING
    if availability not in EventAvailability.values:
        availability = ''
    if sort not in EventSort.values:
        sort = EventSort.SOONEST

    category_id = int(category_filter) if category_filter.isdigit() else None

    try:
        date_from = (
            datetime.date.fromisoformat(date_from_value)
            if date_from_value else None
        )
    except ValueError:
        date_from = None
    try:
        date_to = (
            datetime.date.fromisoformat(date_to_value)
            if date_to_value else None
        )
    except ValueError:
        date_to = None

    events = selectors.public_events(
        search=search,
        category_id=category_id,
        availability=availability,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
        status=status_filter,
    )
    paginator = Paginator(events, 12)
    page = paginator.get_page(request.GET.get('page'))

    filters_active = bool(
        search or category_filter or availability or date_from_value
        or date_to_value or status_filter != EventListStatus.UPCOMING
        or sort != EventSort.SOONEST
    )
    return render(request, 'events/event_list.html', {
        'page': page,
        'total_found': paginator.count,
        'search': search,
        'status_filter': status_filter,
        'categories': selectors.categories(),
        'category_filter': category_filter,
        'availability': availability,
        'date_from': date_from_value,
        'date_to': date_to_value,
        'sort': sort,
        'filters_active': filters_active,
    })


def event_detail(request, event_id):
    """Render an event detail page."""
    event = selectors.event_for_detail(event_id, request.user)
    return render(request, 'events/event_detail.html', {
        'event': event,
        'is_registered': selectors.is_user_registered(
            request.user,
            event,
        ),
        'related_events': selectors.related_public_events(event),
    })


def register(request):
    """Register a new student account."""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.profile.onboarding_preference = (
                form.cleaned_data['onboarding_preference']
            )
            user.profile.save()
            login(request, user)
            return redirect('event_list')
    else:
        form = RegisterForm()
    return render(request, 'events/register.html', {'form': form})


def user_login(request):
    """Authenticate a user."""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect('admin_dashboard')
            return redirect('event_list')
        return render(request, 'events/login.html', {
            'error': 'Invalid username or password.',
        })
    return render(request, 'events/login.html')


def user_logout(request):
    """Log out a user."""
    logout(request)
    return redirect('event_list')
