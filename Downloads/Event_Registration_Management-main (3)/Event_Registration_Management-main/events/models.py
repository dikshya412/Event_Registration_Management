from django.db import models
from django.contrib.auth.models import User 
from django.utils import timezone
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
    description = models.TextField()
    image = models.ImageField(
        upload_to='event_images/',
        blank= True,
        null = True
    )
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
    
    @property
    def status(self):
        if self.end_time is None:
            return 'Unscheduled'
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
            return 'Completed'
        elif start <= now:
            return 'Ongoing'
        return 'Upcoming'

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
    @property
    def can_cancel(self):
        # cancelling is only possible before the event starts
        return timezone.now() < self.event.start_datetime 

    def __str__(self):
        return f"{self.student.username} - {self.event.title}"
