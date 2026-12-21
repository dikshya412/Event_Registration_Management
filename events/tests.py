from datetime import time, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from .models import Category, Event, Registration
class EventModelTest(TestCase):

    def setUp(self):
        self.organizer = User.objects.create_user(
            username='organizer',
            password='test-password-123'
        )

    def test_event_status_is_upcoming(self):
        tomorrow = timezone.localdate() + timedelta(days=1)

        event = Event.objects.create(
            title='Django Testing Workshop',
            description='Learn automated testing',
            date=tomorrow,
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Computer Lab',
            organizer=self.organizer
        )

        self.assertEqual(event.status, 'Upcoming')


class EventApprovalTests(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(username='organizer')
        self.student = User.objects.create_user(username='student')
        self.staff = User.objects.create_user(username='staff', is_staff=True)
        self.category = Category.objects.create(name='Workshop')
        self.pending_event = Event.objects.create(
            title='Pending workshop',
            description='Awaiting review',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Main Hall',
            organizer=self.organizer,
            category=self.category,
        )

    def test_unapproved_event_is_hidden_from_public_but_visible_to_organizer_and_staff(self):
        self.assertEqual(
            self.client.get(reverse('event_detail', args=[self.pending_event.id])).status_code,
            404,
        )
        self.client.force_login(self.organizer)
        self.assertEqual(
            self.client.get(reverse('event_detail', args=[self.pending_event.id])).status_code,
            200,
        )
        self.client.force_login(self.staff)
        self.assertEqual(
            self.client.get(reverse('event_detail', args=[self.pending_event.id])).status_code,
            200,
        )

    def test_only_approved_events_appear_in_public_event_queries(self):
        approved_event = Event.objects.create(
            title='Approved workshop',
            description='Ready for students',
            date=timezone.localdate() + timedelta(days=2),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Library',
            organizer=self.organizer,
            category=self.category,
            approval_status='approved',
        )

        list_response = self.client.get(reverse('event_list'), {'status': 'all'})
        home_response = self.client.get(reverse('home'))

        self.assertContains(list_response, approved_event.title)
        self.assertNotContains(list_response, self.pending_event.title)
        self.assertContains(home_response, approved_event.title)
        self.assertNotContains(home_response, self.pending_event.title)
        self.assertEqual(home_response.context['categories'][0].event_count, 1)

    def test_pending_event_rejects_registration(self):
        self.client.force_login(self.student)

        response = self.client.post(
            reverse('event_register', args=[self.pending_event.id])
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(Registration.objects.filter(event=self.pending_event).exists())
        