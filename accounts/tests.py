from datetime import time

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from events.models import Event, Registration
from .models import OrganizerRequest, UserProfile


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username='admin',
            password='test-password-123',
            is_staff=True,
        )
        self.student = User.objects.create_user(
            username='student',
            password='test-password-123',
        )

    def test_staff_dashboard_shows_sitewide_totals_and_recent_activity(self):
        event = Event.objects.create(
            title='Campus Workshop',
            description='A workshop for students',
            date=timezone.localdate(),
            time=time(10, 0),
            venue='Main Hall',
            organizer=self.staff_user,
        )
        Registration.objects.create(student=self.student, event=event)
        OrganizerRequest.objects.create(
            user=self.student,
            reason='I would like to organize campus events.',
        )
        self.client.force_login(self.staff_user)

        response = self.client.get('/dashboard/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_events'], 1)
        self.assertEqual(response.context['total_users'], 2)
        self.assertEqual(response.context['total_registrations'], 1)
        self.assertEqual(response.context['pending_requests'], 1)
        self.assertEqual(response.context['recent_events'][0].registration_count, 1)
        self.assertEqual(len(response.context['daily_chart_labels']), 30)
        self.assertEqual(len(response.context['daily_chart_data']), 30)
        self.assertEqual(sum(response.context['daily_chart_data']), 1)
        self.assertContains(response, 'Campus Workshop')
        self.assertContains(response, 'Organizer requests')

    def test_non_staff_user_cannot_access_dashboard(self):
        self.client.force_login(self.student)

        response = self.client.get('/dashboard/')

        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response['Location'])

    def test_staff_login_redirects_to_dashboard(self):
        response = self.client.post('/events/login/', {
            'username': 'admin',
            'password': 'test-password-123',
        })

        self.assertRedirects(response, '/dashboard/')

    def test_staff_can_approve_organizer_request_from_dashboard(self):
        organizer_request = OrganizerRequest.objects.create(
            user=self.student,
            reason='I would like to organize campus events.',
        )
        self.client.force_login(self.staff_user)

        response = self.client.post(
            f'/accounts/admin-dashboard/organizer/{organizer_request.id}/approve/'
        )

        organizer_request.refresh_from_db()
        self.assertRedirects(response, '/dashboard/')
        self.assertEqual(organizer_request.status, 'approved')
        self.assertIsNotNone(organizer_request.reviewed_at)
        self.assertEqual(
            UserProfile.objects.get(user=self.student).role,
            'organizer',
        )

    def test_staff_can_approve_event_from_dashboard(self):
        event = Event.objects.create(
            title='Pending workshop',
            description='Awaiting approval',
            date=timezone.localdate(),
            time=time(10, 0),
            venue='Main Hall',
            organizer=self.staff_user,
        )
        self.client.force_login(self.staff_user)

        response = self.client.post(
            f'/accounts/admin-dashboard/event/{event.id}/approve/'
        )

        event.refresh_from_db()
        self.assertRedirects(response, '/dashboard/')
        self.assertEqual(event.approval_status, 'approved')

# Create your tests here.
