from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import UserProfile
from events.models import Category, Event, Registration


KATHMANDU = ZoneInfo('Asia/Kathmandu')


class Command(BaseCommand):
    help = 'Create sample categories, users, events, and registrations.'

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('seed_demo is available only when DEBUG=True.')

        today = timezone.localdate(timezone=KATHMANDU)
        organizers = [
            self._user('demo_organizer_1', 'organizer'),
            self._user('demo_organizer_2', 'organizer'),
        ]
        students = [
            self._user(f'demo_student_{index}', 'student')
            for index in range(10)
        ]
        categories = [
            Category.objects.get_or_create(
                name=f'Demo {name}',
                defaults={'description': f'Sample {name.lower()} events.'},
            )[0]
            for name in ('Workshop', 'Sports', 'Culture', 'Technology', 'Career')
        ]

        events = []
        for index, category in enumerate(categories):
            event_date = today + timedelta(days=index - 2)
            event, _ = Event.objects.get_or_create(
                title=f'Demo {category.name.removeprefix("Demo ")} Event',
                defaults={
                    'description': 'Sample event data created by seed_demo.',
                    'date': event_date,
                    'time': time(10, 0),
                    'end_time': time(12, 0),
                    'venue': f'Demo Hall {index + 1}',
                    'category': category,
                    'organizer': organizers[index % len(organizers)],
                    'capacity': 50,
                    'approval_status': 'approved',
                },
            )
            events.append(event)

        for day_index in range(30):
            student = students[day_index % len(students)]
            event = events[(day_index + day_index // len(students)) % len(events)]
            registration, _ = Registration.objects.get_or_create(
                student=student,
                event=event,
            )
            registered_at = timezone.make_aware(
                datetime.combine(today - timedelta(days=29 - day_index), time(12, 0)),
                KATHMANDU,
            )
            Registration.objects.filter(pk=registration.pk).update(
                registered_at=registered_at
            )

        self.stdout.write(self.style.SUCCESS(
            'Demo categories, users, events, and 30 registrations are ready.'
        ))

    @staticmethod
    def _user(username, role):
        user, _ = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@example.test',
                'first_name': 'Demo',
                'last_name': 'User',
            },
        )
        user.set_password('demo-password-123')
        user.save(update_fields=['password'])
        profile, _ = UserProfile.objects.get_or_create(user=user)
        if profile.role != role:
            profile.role = role
            profile.save(update_fields=['role'])
        return user
