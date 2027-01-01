from django.utils import timezone 
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404,redirect
from .models import Event, Registration, Category
from .forms import EventForm, RegisterForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q ,F
from django.core.paginator import Paginator
import datetime
import io
import qrcode
import qrcode.image.svg
from django.core import signing
from django.urls import reverse
from django.http import Http404
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

# Create your views here.

def _is_organizer(user):
    # a user without a profile is treated as not an organizer
    profile = getattr(user, 'profile', None)
    return profile is not None and profile.role == 'organizer'

def _can_manage(user, event):
    # must own the event And still be an organizer
    return event.organizer == user and _is_organizer(user)

# homepage
def home(request):
    today = timezone.localdate()

    # Annotate seats taken once, so cards don't query per event
    open_events = Event.objects.select_related('category', 'organizer').annotate(
        taken=Count('registrations')
    ).filter(date__gte=today).order_by('date', 'time')

    upcoming = [e for e in open_events if e.status in ('Upcoming', 'Ongoing')]

    categories = Category.objects.annotate(
        event_count=Count('events', filter=Q(events__date__gte=today))
    ).filter(event_count__gt=0).order_by('-event_count', 'name')

    return render(request, 'events/home.html', {
        'coming_next': upcoming[:3],
        'upcoming_events': upcoming[:6],
        'upcoming_total': len(upcoming),
        'categories': categories,
    })

# for event lists
def event_list(request):
    search = request.GET.get('search','').strip()
    category_filter = request.GET.get('category','')
    # Default view shows upcoming events, 'all' removes the status filter
    status_filter = request.GET.get('status','Upcoming')
    availability = request.GET.get('availability','')
    date_from = request.GET.get('date_from','')
    date_to = request.GET.get('date_to','')
    sort = request.GET.get('sort','soonest')

    events = Event.objects.select_related('category', 'organizer').annotate(
        taken=Count('registrations')
    )
    if search:
        # searches title, description, venue, category and organizer (case-insensitive)
        events = events.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(venue__icontains=search) |
            Q(category__name__icontains=search) |
            Q(organizer__username__icontains=search)
        )

    if category_filter.isdigit():
        events = events.filter(category_id=int(category_filter))

    # F('capacity') lets the database compare two columns of the same row
    if availability == 'open':
        events = events.filter(taken__lt=F('capacity'))
    elif availability == 'full':
        events = events.filter(taken__gte=F('capacity'))

    # invalid dates are ignored instead of crashing
    try:
        if date_from:
            events = events.filter(date__gte=datetime.date.fromisoformat(date_from))
        if date_to:
            events = events.filter(date__lte=datetime.date.fromisoformat(date_to))
    except ValueError:
        pass

    sort_options = {
        'soonest': ('date', 'time'),
        'latest': ('-date', '-time'),
        'newest': ('-created_at',),
        'popular': ('-taken', 'date'),
    }
    if sort not in sort_options:
        sort = 'soonest'
    events = events.order_by(*sort_options[sort])

    # status is a Python property, so it has to be filtered after the query
    if status_filter in ['Upcoming', 'Ongoing', 'Completed', 'Unscheduled']:
        events = [e for e in events if e.status == status_filter]
    else:
        events = list(events)

    paginator = Paginator(events, 12)
    page = paginator.get_page(request.GET.get('page'))

    # "Filters applied" = anything other than the defaults
    filters_active = bool(
        search or category_filter or availability or date_from or date_to
        or status_filter != 'Upcoming' or sort != 'soonest'
    )
    return render(request, 'events/event_list.html', {
        'page': page,
        'total_found': paginator.count,
        'search': search,
        'status_filter': status_filter,
        'categories': Category.objects.all(),
        'category_filter': category_filter,
        'availability': availability,
        'date_from': date_from,
        'date_to': date_to,
        'sort': sort,
        'filters_active': filters_active,
    })

# for each event details
def event_detail(request, event_id):
    event = get_object_or_404(
        Event.objects.select_related('category', 'organizer'),
        id=event_id
    )
    is_registered = False
    if request.user.is_authenticated:
        is_registered = Registration.objects.filter(
            student=request.user,
            event = event
        ).exists()
    # More events from the same category
    related = []
    if event.category:
        candidates = Event.objects.select_related('category').annotate(
            taken=Count('registrations')
        ).filter(
            category=event.category,
            date__gte=timezone.localdate()
        ).exclude(id=event.id).order_by('date', 'time')
        related = [e for e in candidates if e.status in ('Upcoming', 'Ongoing')][:3]

    return render(request, 'events/event_detail.html', {
        'event': event,
        'is_registered': is_registered,
        'related_events': related,
    })

# for creating events - approved organizer only 
@login_required
def event_create(request):
    if not _is_organizer(request.user):
        messages.warning(
            request,
            "Only apprroved organizer can create events. "
            "You can request orgamizer access from the menu."
        )
        return redirect('event_list')
    
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.organizer = request.user
            event.save()
            messages.success(
                request,
                "Event created successfully"
            )
            return redirect('organizer_dashboard')
    else:
        form = EventForm()

    return render(request, 'events/event_form.html', {
        'form': form
    })

# for editing events 
@login_required
def event_update(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if not _can_manage(request.user, event):
        return HttpResponseForbidden(
            "You are not allowed to edit this event."
        )

    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            form.save()
            return redirect('event_detail', event_id=event.id)
    else:
        form = EventForm(instance=event)

    return render(request, 'events/event_form.html', {
        'form': form,
        'event': event
    })

# for delete 
@login_required
def event_delete(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if not _can_manage(request.user, event):
        return HttpResponseForbidden(
            "You are not allowed to delete this event."
        )

    if request.method == 'POST':
        event.delete()
        return redirect('event_list')
    
    return render(request, 'events/event_confirm_delete.html', {
        'event': event
    })

# for registration 
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.profile.onboarding_preference = (
                form.cleaned_data['onboarding_preference']
            )
            user.profile.save()
            login(request, user)
            if user.profile.onboarding_preference == 'organize_events':
                messages.info(
                    request,
                    'To create events, send a request for organizer access.'
                )
                return redirect('organizer_request')
            return redirect('event_list')    
    else:
        form = RegisterForm()

    return render(request, 'events/register.html', {
        'form': form
    })

# for login 
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(
            request,
            username=username,
            password=password
        )
        if user is not None:
            login(request, user)
            # go back to the page the user wanted, only if it is on this site
            next_url = request.GET.get('next', '')
            if url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect('event_list')
        return render(request, 'events/login.html', {
            'error': 'Invalid username or password.'
        })
    
    return render(request, 'events/login.html')

# for logout
@require_POST
def user_logout(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')

# for registration 
@login_required
def event_register(request, event_id):
    if request.method != 'POST':
        return redirect('event_detail', event_id=event_id)

    with transaction.atomic():
        # Lock this event row so two students can't take the last seat at once
        event = get_object_or_404(
            Event.objects.select_for_update(),
            id=event_id
        )
        # already registered?
        if Registration.objects.filter(student=request.user, event=event).exists():
            messages.info(request, 'You are already registered for this event.')
            return redirect('event_detail', event_id=event.id)

        # deadline passed (or event already started)?
        if timezone.now() >= event.registration_closes_at:
            messages.error(request, 'Registration for this event is closed.')
            return redirect('event_detail', event_id=event.id)

        # event full?
        if event.is_full:
            messages.error(request, 'Sorry, this event is full. No seats are left.')
            return redirect('event_detail', event_id=event.id)

        Registration.objects.create(student=request.user, event=event)

    messages.success(request, 'You have successfully registered for this event!')
    return redirect('event_detail', event_id=event.id)

# for registration page 
@login_required
def my_registrations(request):
    registrations = Registration.objects.filter(
        student=request.user
    ).select_related('event')

    return render(request,'events/my_registrations.html',{'registrations': registrations})

# for cancel 
@login_required
def cancel_registration(request, registration_id):
    registration = get_object_or_404(
        Registration,
        id=registration_id,
        student=request.user
    )

    if request.method == 'POST':
        if not registration.can_cancel:
            messages.error(
                request,"This event has already started, so the registration can no longer be cancelled."
            )
            return redirect('my_registrations')
        
        registration.delete()
        messages.success(
            request,
            'Your event registration has been cancelled.'
        )
        return redirect('my_registrations')

    return redirect('my_registrations')


@login_required
def event_attendees(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if not _can_manage(request.user, event):
        return HttpResponseForbidden("You are not allowed to view these registrations.")

    # Attendance can only be recorded once the event has started
    can_mark = event.status in ('Ongoing', 'Completed')

    registrations = Registration.objects.filter(
        event=event
    ).select_related('student').order_by('registered_at')

    if request.method == 'POST':
        if not can_mark:
            messages.error(
                request,
                'Attendance can only be recorded after the event has started.'
            )
            return redirect('event_attendees', event_id=event.id)

        # Ticked boxes = attended. Everyone else = not attended.
        attended_ids = [
            int(i) for i in request.POST.getlist('attended') if i.isdigit()
        ]
        registrations.filter(id__in=attended_ids).update(attended=True)
        registrations.exclude(id__in=attended_ids).update(attended=False)

        messages.success(request, 'Attendance saved.')
        return redirect('event_attendees', event_id=event.id)

    attended_count = registrations.filter(attended=True).count()

    return render(request,'events/event_attendees.html',{
            'event': event,
            'registrations': registrations,
            'can_mark': can_mark,
            'attended_count': attended_count,
        })

def _ticket_token(registration):   # '_' mean internal helper function meant to be used only within this file
    # signed, not stored 
    return signing.dumps(registration.id, salt='ticket')

@login_required
def ticket(request, registration_id):
    registration = get_object_or_404(
        Registration.objects.select_related('event', 'student__profile'),
        id = registration_id,
        student = request.user  #student can only open their own tickets
    )

    scan_url = request.build_absolute_uri(
        reverse('ticket_checkin', args =[_ticket_token(registration)])
    )
    image = qrcode.make(
        scan_url,
        image_factory=qrcode.image.svg.SvgPathImage,
        box_size = 10,
        border =1,
    )
    buffer = io.BytesIO()
    image.save(buffer)
    qr_svg = buffer.getvalue().decode().split('?>',1)[-1]  #drop the xml header

    return render(request, 'events/ticket.html',{
        'registration':registration,
        'event': registration.event,
        'qr_svg':qr_svg,
    })

@login_required
def ticket_checkin(request, token):
    # verify the signed token
    try:
        registration_id = signing.loads(token, salt='ticket')
    except signing.BadSignature:
        raise Http404("Invalid ticket")

    # retrieve registration
    registration = get_object_or_404(
        Registration.objects.select_related('event','student'),
        id = registration_id
    )
    event = registration.event

    # verify organizer permission 
    if not _can_manage(request.user, event):
        return render(request, 'events/checkin.html',{
            'state':'forbidden',
            'registration':registration,
            'event':event,
        }, status=403)

    if event.status == 'Completed':
        state = 'ended'
    elif event.status !='Ongoing':
        state = 'not_started'
    elif registration.attended:
        state = 'already'
    else:
        registration.attended = True
        registration.save(update_fields=['attended'])
        state = 'checked_in'

    return render(request, 'events/checkin.html',{
        'state':state,
        'registration':registration,
        'event':event,
    })
