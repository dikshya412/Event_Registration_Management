from django.utils import timezone 
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404,redirect
from .models import Event, Registration, Category
from .forms import EventForm, RegisterForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
# Create your views here.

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
    status_filter = request.GET.get('status','')
    category_filter = request.GET.get('category','')

    events = Event.objects.select_related('category','organizer').annotate(taken=Count('registrations')).order_by('-created_at')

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

    if status_filter in ['Upcoming', 'Ongoing', 'Completed', 'Unscheduled']:
        events = [
            event for event in events
            if event.status == status_filter
        ]

    return render(request, 'events/event_list.html', {
        'events': events,
        'search': search,
        'status_filter':status_filter,
        'categories': Category.objects.all(),
        'category_filter': category_filter,
    })

# for each event details
def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    is_registered = False

    if request.user.is_authenticated:
        is_registered = Registration.objects.filter(
            student=request.user,
            event = event
        ).exists()

    registration_count = Registration.objects.filter(event=event).count()

    return render(request, 'events/event_detail.html', {
        'event': event,
        'is_registered': is_registered,
        'registration_count':registration_count
    })

# for creating events - approved organizer only 
@login_required
def event_create(request):
    if request.user.profile.role != 'organizer':
        messages.warning(
            request,
            "Only apprroved organizer can create events. "
            "You can request orgamizer access from the menu."
        )
        return redirect('event_list')
    
    if request.method == 'POST':
        form = EventForm(request.POST)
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
    if event.organizer != request.user:
        return HttpResponse(
            "You are not allowed to edit this event."
        )

    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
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
    if event.organizer != request.user:
        return HttpResponse(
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
            return redirect('event_list')
        return render(request, 'events/login.html', {
            'error': 'Invalid username or password.'
        })
    
    return render(request, 'events/login.html')

# for logout
def user_logout(request):
    logout(request)
    return redirect('event_list')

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

    if event.organizer != request.user:
        return HttpResponse("You are not allowed to view these registrations.")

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
