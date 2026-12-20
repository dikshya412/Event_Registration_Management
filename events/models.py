from django.db import models
from django.db.models import Count, Q
from django.contrib.auth.models import User 
from django.utils import timezone
from django_ckeditor_5.fields import CKEditor5Field

from .constants import ApprovalStatus, EventStatus
from .sanitizers import sanitize_rich_text


class EventQuerySet(models.QuerySet):
    def public(self):
        return self.filter(approval_status=ApprovalStatus.APPROVED)

    def approved(self):
        return self.public()

    def pending(self):
        return self.filter(approval_status=ApprovalStatus.PENDING)

    def upcoming(self):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()
        return self.filter(end_time__isnull=False).filter(
            Q(date__gt=today) |
            Q(date=today, time__gt=current_time)
        )

    def ongoing(self):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()
        return self.filter(end_time__isnull=False).filter(
            date=today,
            time__lte=current_time,
            end_time__gt=current_time,
        )

    def completed(self):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()
        return self.filter(end_time__isnull=False).filter(
            Q(date__lt=today) |
            Q(date=today, end_time__lt=current_time)
        )

    def unscheduled(self):
        return self.filter(end_time__isnull=True)

    def for_organizer(self, user):
        return self.filter(organizer=user)

    def with_registration_counts(self):
        return self.annotate(taken=Count('registrations'))


class EventManager(models.Manager.from_queryset(EventQuerySet)):
    pass

# Create your models here.
class Category(models.Model):
    name = models.CharField(max_length=100,unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'  #fixes django's grammar, without it the admin would say "Categorys"

    def __str__(self):  #controls what the dropdown shows,without it, you'd see "Category object(1)"
        return self.name
    
class Event(models.Model):
    title = models.CharField(max_length=200)
    description = CKEditor5Field()
    date = models.DateField()
    time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)
    venue = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,  #events stay and their category becomes empty -> more safest
        null=True,
        blank=True,
        related_name='events'
    )
    capacity = models.PositiveIntegerField(
        default=50,
        help_text="Maximum number of students who can register."
    )
    registration_deadline = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Leave empty to close registration when the event starts."
    )
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    objects = EventManager()

    class Meta:
        indexes = [
            models.Index(
                fields=['approval_status', 'date'],
                name='event_approval_date_idx',
            ),
            models.Index(
                fields=['category', 'date'],
                name='event_category_date_idx',
            ),
        ]
    
    @property
    def status(self):
        if self.end_time is None:
            return EventStatus.UNSCHEDULED
        current_tz = timezone.get_current_timezone()
        now = timezone.localtime()

        start = timezone.make_aware(
            timezone.datetime.combine(self.date, self.time),
            current_tz
        )
        end = timezone.make_aware(
            timezone.datetime.combine(self.date, self.end_time),
            current_tz
        )
        if end < now:
            return EventStatus.COMPLETED
        elif start <= now:
            return EventStatus.ONGOING
        return EventStatus.UPCOMING

    organizer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='organized_events'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def start_datetime(self):
        return timezone.make_aware(
            timezone.datetime.combine(self.date, self.time),
            timezone.get_current_timezone()
        )
    
    @property
    def registration_closes_at(self):
        # If no deadline was set, registration closes when the event starts
        return self.registration_deadline or self.start_datetime

    @property
    def seats_taken(self):
        taken = getattr(self,'taken',None)
        if taken is None:
            taken = self.registrations.count()
        return taken

    @property
    def seats_left(self):
        return max(self.capacity - self.seats_taken, 0)
    
    @property
    def percent_full(self):
        if self.capacity == 0:
            return 100
        return min(round(self.seats_taken * 100 / self.capacity), 100)

    @property
    def fill_level(self):
        if self.is_full:
            return 'full'
        if self.percent_full >= 85:
            return 'almost'
        return 'ok'
    
    @property
    def is_full(self):
        return self.seats_left == 0

    @property
    def is_registration_open(self):
        return timezone.now() < self.registration_closes_at and not self.is_full
    
    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.description = sanitize_rich_text(self.description)
        super().save(*args, **kwargs)

class Registration(models.Model):
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='registrations'
    )

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'
    )

    registered_at = models.DateTimeField(auto_now_add=True)
    attended = models.BooleanField(default=False)

    class Meta:
        constraints = [
        models.UniqueConstraint(
            fields=['student', 'event'],
            name='unique_student_event_registration'
        )
    ]

    def __str__(self):
        return f"{self.student.username} - {self.event.title}"
