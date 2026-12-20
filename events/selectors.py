import datetime
from typing import Any

from django.contrib.auth.models import User
from django.db.models import Count, F, Q, QuerySet
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone

from ERS.accounts.models import (
    OrganizerRequest,
    OrganizerRequestStatus,
)

from .constants import (
    ApprovalStatus,
    EventAvailability,
    EventListStatus,
    EventSort,
    EventStatus,
)
from .exceptions import (
    EventNotFound,
    EventOwnershipRequired,
    RegistrationNotFound,
)
from .models import Category, Event, Registration


def public_events(
    *,
    search: str = '',
    category_id: int | None = None,
    availability: str = '',
    date_from: datetime.date | None = None,
    date_to: datetime.date | None = None,
    sort: str = EventSort.SOONEST,
    status: str = EventListStatus.UPCOMING,
) -> QuerySet[Event]:
    """Return filtered public events with registration counts."""
    events = Event.objects.public().with_registration_counts()

    if search:
        events = events.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(venue__icontains=search) |
            Q(category__name__icontains=search) |
            Q(organizer__username__icontains=search)
        )
    if category_id is not None:
        events = events.filter(category_id=category_id)
    if availability == EventAvailability.OPEN:
        events = events.filter(taken__lt=F('capacity'))
    elif availability == EventAvailability.FULL:
        events = events.filter(taken__gte=F('capacity'))
    if date_from:
        events = events.filter(date__gte=date_from)
    if date_to:
        events = events.filter(date__lte=date_to)

    if status == EventListStatus.UPCOMING:
        events = events.upcoming()
    elif status == EventListStatus.ONGOING:
        events = events.ongoing()
    elif status == EventListStatus.COMPLETED:
        events = events.completed()
    elif status == EventListStatus.UNSCHEDULED:
        events = events.unscheduled()

    sort_options = {
        EventSort.SOONEST: ('date', 'time'),
        EventSort.LATEST: ('-date', '-time'),
        EventSort.NEWEST: ('-created_at',),
        EventSort.POPULAR: ('-taken', 'date'),
    }
    return events.select_related(
        'category',
        'organizer',
    ).order_by(*sort_options.get(sort, sort_options[EventSort.SOONEST]))


def public_home_events() -> list[Event]:
    """Return upcoming and ongoing approved events for the homepage."""
    today = timezone.localdate()
    events = Event.objects.public().with_registration_counts().filter(
        date__gte=today,
    ).select_related('category', 'organizer').order_by('date', 'time')
    return [
        event for event in events
        if event.status in (EventStatus.UPCOMING, EventStatus.ONGOING)
    ]


def public_categories() -> QuerySet[Category]:
    """Return categories that contain approved future events."""
    today = timezone.localdate()
    return Category.objects.annotate(
        event_count=Count(
            'events',
            filter=Q(
                events__date__gte=today,
                events__approval_status=ApprovalStatus.APPROVED,
            ),
        )
    ).filter(event_count__gt=0).order_by('-event_count', 'name')


def event_for_detail(event_id: int, user: User) -> Event:
    """Return an event visible to the requesting user."""
    events = Event.objects.select_related('category', 'organizer')
    if user.is_authenticated and not user.is_staff:
        events = events.filter(
            Q(approval_status=ApprovalStatus.APPROVED) |
            Q(organizer=user)
        )
    elif not user.is_authenticated:
        events = events.public()
    return get_object_or_404(events, id=event_id)


def is_user_registered(user: User, event: Event) -> bool:
    """Return whether a user has registered for an event."""
    if not user.is_authenticated:
        return False
    return Registration.objects.filter(student=user, event=event).exists()


def related_public_events(event: Event) -> list[Event]:
    """Return up to three approved related events."""
    if not event.category:
        return []
    candidates = Event.objects.public().with_registration_counts().filter(
        category=event.category,
        date__gte=timezone.localdate(),
    ).exclude(id=event.id).select_related('category').order_by('date', 'time')
    return [
        candidate for candidate in candidates
        if candidate.status in (
            EventStatus.UPCOMING,
            EventStatus.ONGOING,
        )
    ][:3]


def categories() -> QuerySet[Category]:
    """Return all event categories."""
    return Category.objects.all()


def event_for_update(event_id: int) -> Event:
    """Return an event row locked for a transaction."""
    try:
        return Event.objects.select_for_update().get(pk=event_id)
    except Event.DoesNotExist as exc:
        raise EventNotFound from exc


def event_for_organizer(event_id: int, user: User) -> Event:
    """Return an event owned by a user."""
    try:
        return Event.objects.for_organizer(user).get(pk=event_id)
    except Event.DoesNotExist as exc:
        raise EventOwnershipRequired from exc


def organizer_events(user: User) -> QuerySet[Event]:
    """Return an organizer's events with registration counts."""
    return Event.objects.for_organizer(user).with_registration_counts().order_by(
        '-created_at'
    )


def my_registrations(user: User) -> QuerySet[Registration]:
    """Return a student's registrations."""
    return Registration.objects.filter(student=user).select_related(
        'event',
        'event__category',
        'event__organizer',
    ).order_by('-registered_at')


def registration_for_update(
    registration_id: int,
    user: User,
) -> Registration:
    """Return a user's registration row locked for a transaction."""
    try:
        return Registration.objects.select_for_update().select_related(
            'event'
        ).get(pk=registration_id, student=user)
    except Registration.DoesNotExist as exc:
        raise RegistrationNotFound from exc


def registration_count(event: Event) -> int:
    """Return the number of registrations for an event."""
    return Registration.objects.filter(event=event).count()


def is_registered(user: User, event: Event) -> bool:
    """Return whether a user is already registered for an event."""
    return Registration.objects.filter(student=user, event=event).exists()


def event_attendees(
    event_id: int,
    user: User,
) -> tuple[Event, QuerySet[Registration]]:
    """Return an owned event and its attendee registrations."""
    event = event_for_organizer(event_id, user)
    registrations = Registration.objects.filter(event=event).select_related(
        'student'
    ).order_by('registered_at')
    return event, registrations


def attendance_registrations(event: Event) -> QuerySet[Registration]:
    """Return registrations that can be updated for attendance."""
    return Registration.objects.filter(event=event)


def organizer_registration_count(user: User) -> int:
    """Return the number of registrations for an organizer's events."""
    return Registration.objects.filter(event__organizer=user).count()


def dashboard_stats() -> dict[str, int]:
    """Return dynamic dashboard statistics."""
    approved = Event.objects.approved()
    return {
        'total_events': Event.objects.count(),
        'total_registrations': Registration.objects.count(),
        'upcoming': approved.upcoming().count(),
        'ongoing': approved.ongoing().count(),
        'completed': approved.completed().count(),
        'pending_approval': Event.objects.pending().count(),
    }


def pending_events(limit: int = 4) -> list[Event]:
    """Return the latest pending events."""
    return list(
        Event.objects.pending().select_related(
            'organizer',
            'category',
        ).order_by('-created_at')[:limit]
    )


def pending_organizer_requests(limit: int = 4) -> list[OrganizerRequest]:
    """Return the latest pending organizer requests."""
    return list(
        OrganizerRequest.objects.filter(
            status=OrganizerRequestStatus.PENDING
        ).select_related(
            'user'
        ).order_by('-requested_at')[:limit]
    )


def chart_data() -> dict[str, dict[str, list]]:
    """Return database-backed chart labels and values."""
    category_rows = list(
        Category.objects.annotate(
            registration_count=Count('events__registrations')
        ).values('name', 'registration_count').order_by('name')
    )

    end_date = timezone.localdate()
    start_date = end_date - datetime.timedelta(days=29)
    daily_rows = Registration.objects.annotate(
        day=TruncDate('registered_at')
    ).filter(day__range=(start_date, end_date)).values(
        'day'
    ).annotate(count=Count('id'))
    daily_counts = {
        row['day']: row['count']
        for row in daily_rows
    }
    daily_labels = []
    daily_values = []
    for offset in range(30):
        day = start_date + datetime.timedelta(days=offset)
        daily_labels.append(day.isoformat())
        daily_values.append(daily_counts.get(day, 0))

    top_events = list(
        Event.objects.with_registration_counts().values(
            'title',
            'taken',
        ).order_by('-taken', 'title')[:5]
    )

    return {
        'category': {
            'labels': [row['name'] for row in category_rows],
            'values': [
                row['registration_count'] for row in category_rows
            ],
        },
        'daily': {
            'labels': daily_labels,
            'values': daily_values,
        },
        'top_events': {
            'labels': [row['title'] for row in top_events],
            'values': [row['taken'] for row in top_events],
        },
    }


def report_data(
    date_from: datetime.date | None,
    date_to: datetime.date | None,
) -> dict[str, Any]:
    """Return registration and attendance report data."""
    registrations = Registration.objects.all()
    if date_from:
        registrations = registrations.filter(
            registered_at__date__gte=date_from
        )
    if date_to:
        registrations = registrations.filter(
            registered_at__date__lte=date_to
        )

    total = registrations.count()
    attended = registrations.filter(attended=True).count()
    events_with_registrations = registrations.values(
        'event_id'
    ).distinct().count()

    category_rows = list(
        registrations.values('event__category__name').annotate(
            total=Count('id'),
            attended=Count('id', filter=Q(attended=True)),
        ).order_by('event__category__name')
    )
    popular_events = list(
        registrations.values('event_id', 'event__title').annotate(
            total=Count('id'),
            attended=Count('id', filter=Q(attended=True)),
        ).order_by('-total', 'event__title')[:5]
    )

    return {
        'total': total,
        'attended': attended,
        'events_with_registrations': events_with_registrations,
        'attendance_rate': (
            round((attended / total * 100), 1) if total else 0
        ),
        'category_rows': category_rows,
        'popular_events': popular_events,
    }


def organizer_request(request_id: int) -> OrganizerRequest:
    """Return an organizer request by primary key."""
    return get_object_or_404(
        OrganizerRequest.objects.select_related('user'),
        pk=request_id,
    )
