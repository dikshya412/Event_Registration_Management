from datetime import time, timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.test import TestCase
from django.utils import timezone

from ERS.accounts.models import UserRole

from .constants import (
    ApprovalStatus,
    EventListStatus,
    EventStatus,
)
from .exceptions import (
    AlreadyRegistered,
    AttendanceUnavailable,
    EventFull,
    EventOwnershipRequired,
    InvalidTransition,
    RegistrationClosed,
    StaffCannotRegister,
)
from .forms import EventForm, ReportRangeForm
from .models import Event, Registration
from .sanitizers import plain_text_excerpt, sanitize_rich_text
from .services import (
    approve_event,
    build_report_data,
    create_event,
    delete_event,
    reject_event,
    register_for_event,
    save_attendance,
    update_event,
)
from . import selectors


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

        self.assertEqual(event.status, EventStatus.UPCOMING)

    def test_new_event_is_pending_approval(self):
        event = Event.objects.create(
            title='Pending Workshop',
            description='Awaiting approval',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Computer Lab',
            organizer=self.organizer,
        )

        self.assertEqual(event.approval_status, ApprovalStatus.PENDING)

    def test_model_save_sanitizes_description(self):
        event = Event.objects.create(
            title='Sanitized Workshop',
            description=(
                '<p>Allowed <strong>formatting</strong>'
                '<script>alert("bad")</script>'
                '<img src="x" onerror="alert(1)">'
                '</p>'
            ),
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Computer Lab',
            organizer=self.organizer,
        )

        event.refresh_from_db()
        self.assertIn('<strong>formatting</strong>', event.description)
        self.assertNotIn('<script', event.description)
        self.assertNotIn('onerror', event.description)


class RichTextSanitizerTest(TestCase):
    def test_allowed_formatting_survives(self):
        value = (
            '<p><strong>Bold</strong> <em>Italic</em>'
            '<a href="https://example.com" target="_blank">Link</a></p>'
        )

        sanitized = sanitize_rich_text(value)

        self.assertIn('<strong>Bold</strong>', sanitized)
        self.assertIn('<em>Italic</em>', sanitized)
        self.assertIn('href="https://example.com"', sanitized)
        self.assertIn('rel="noopener noreferrer"', sanitized)

    def test_script_and_onerror_are_stripped(self):
        value = (
            '<p onclick="alert(1)">Text'
            '<script>alert(1)</script>'
            '<img src="x" onerror="alert(1)">'
            '</p>'
        )

        sanitized = sanitize_rich_text(value)

        self.assertNotIn('<script', sanitized)
        self.assertNotIn('onclick', sanitized)
        self.assertNotIn('onerror', sanitized)

    def test_excerpt_strips_html(self):
        value = (
            '<p>Hello <strong>world</strong></p>'
            '<script>alert(1)</script>'
        )

        self.assertEqual(
            plain_text_excerpt(value),
            'Hello world',
        )


class ReportRangeFormTest(TestCase):
    def test_valid_range(self):
        form = ReportRangeForm({
            'date_from': '2026-01-01',
            'date_to': '2026-01-31',
        })

        self.assertTrue(form.is_valid())

    def test_start_must_precede_end(self):
        form = ReportRangeForm({
            'date_from': '2026-02-01',
            'date_to': '2026-01-31',
        })

        self.assertFalse(form.is_valid())
        self.assertIn(
            'The start date must be on or before the end date.',
            form.non_field_errors(),
        )


class EventApprovalTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='organizer',
            password='test-password-123',
        )
        self.staff = User.objects.create_user(
            username='staff',
            password='test-password-123',
            is_staff=True,
        )
        self.event = Event.objects.create(
            title='Approval Test',
            description='Test event approval',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Main Hall',
            organizer=self.organizer,
        )

    def test_public_list_shows_only_approved_events(self):
        self.event.approval_status = ApprovalStatus.APPROVED
        self.event.save(update_fields=['approval_status'])
        pending_event = Event.objects.create(
            title='Pending Event',
            description='Not public',
            date=timezone.localdate() + timedelta(days=2),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Main Hall',
            organizer=self.organizer,
        )

        response = self.client.get(reverse('event_list'))

        self.assertContains(response, self.event.title)
        self.assertNotContains(response, pending_event.title)

    def test_staff_can_approve_event(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse('approve_event', args=[self.event.id])
        )

        self.assertRedirects(response, reverse('admin_dashboard'))
        self.event.refresh_from_db()
        self.assertEqual(
            self.event.approval_status,
            ApprovalStatus.APPROVED,
        )

    def test_staff_dashboard_renders(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard Overview')

    def test_non_staff_cannot_approve_event(self):
        self.client.force_login(self.organizer)

        response = self.client.post(
            reverse('approve_event', args=[self.event.id])
        )

        self.assertEqual(response.status_code, 302)
        self.event.refresh_from_db()
        self.assertEqual(
            self.event.approval_status,
            ApprovalStatus.PENDING,
        )

    def test_owner_can_view_pending_event_detail(self):
        self.client.force_login(self.organizer)

        response = self.client.get(
            reverse('event_detail', args=[self.event.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_non_organizer_cannot_create_event(self):
        self.client.force_login(self.organizer)

        response = self.client.get(reverse('event_create'))

        self.assertRedirects(response, reverse('event_list'))

    def test_organizer_can_create_event(self):
        self.organizer.profile.role = UserRole.ORGANIZER
        self.organizer.profile.save(update_fields=['role'])
        self.client.force_login(self.organizer)

        response = self.client.get(reverse('event_create'))

        self.assertEqual(response.status_code, 200)


class StaffRedirectTest(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username='staff',
            password='test-password-123',
            is_staff=True,
        )
        self.organizer = User.objects.create_user(
            username='staff-test-organizer',
            password='test-password-123',
        )
        self.pending_event = Event.objects.create(
            title='Staff Preview',
            description='Pending event preview',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
        )

    def test_staff_redirected_from_home_and_event_list(self):
        self.client.force_login(self.staff)

        home_response = self.client.get(reverse('home'))
        events_response = self.client.get(reverse('event_list'))

        self.assertRedirects(
            home_response,
            reverse('admin_dashboard'),
        )
        self.assertRedirects(
            events_response,
            reverse('admin_dashboard'),
        )

    def test_staff_can_access_dashboard(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)

    def test_staff_can_preview_pending_event(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse('event_detail', args=[self.pending_event.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.pending_event.title)

    def test_non_staff_cannot_access_dashboard(self):
        self.client.force_login(self.organizer)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_staff_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': self.staff.username,
                'password': 'test-password-123',
            },
        )

        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_django_admin_login_redirects_staff_to_dashboard(self):
        response = self.client.post(
            reverse('admin:login'),
            {
                'username': self.staff.username,
                'password': 'test-password-123',
                'next': reverse('admin:index'),
            },
        )

        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_staff_cannot_register_for_event(self):
        approved_event = Event.objects.create(
            title='Staff Registration',
            description='Staff cannot register',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )

        with self.assertRaises(StaffCannotRegister):
            register_for_event(self.staff, approved_event.id)


class EventManagerTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='manager-organizer',
            password='test-password-123',
        )
        self.student = User.objects.create_user(
            username='manager-student',
            password='test-password-123',
        )

    def test_manager_methods_filter_events(self):
        approved = Event.objects.create(
            title='Approved',
            description='Approved event',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )
        pending = Event.objects.create(
            title='Pending',
            description='Pending event',
            date=timezone.localdate() + timedelta(days=2),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
        )
        ongoing = Event.objects.create(
            title='Ongoing',
            description='Ongoing event',
            date=timezone.localdate(),
            time=time(0, 0),
            end_time=time(23, 59),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )
        completed = Event.objects.create(
            title='Completed',
            description='Completed event',
            date=timezone.localdate() - timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )
        Registration.objects.create(student=self.student, event=approved)

        self.assertIn(approved, Event.objects.public())
        self.assertIn(pending, Event.objects.pending())
        self.assertIn(approved, Event.objects.upcoming())
        self.assertIn(ongoing, Event.objects.ongoing())
        self.assertIn(completed, Event.objects.completed())
        self.assertIn(approved, Event.objects.for_organizer(self.organizer))
        annotated = Event.objects.with_registration_counts().get(pk=approved.pk)
        self.assertEqual(annotated.taken, 1)


class RegistrationServiceTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='registration-organizer',
            password='test-password-123',
        )
        self.student = User.objects.create_user(
            username='registration-student',
            password='test-password-123',
        )
        self.event = Event.objects.create(
            title='Registration Test',
            description='Registration service test',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )

    def test_register_for_event(self):
        registration = register_for_event(self.student, self.event.id)

        self.assertEqual(registration.event, self.event)
        self.assertEqual(registration.student, self.student)

    def test_already_registered(self):
        Registration.objects.create(student=self.student, event=self.event)

        with self.assertRaises(AlreadyRegistered):
            register_for_event(self.student, self.event.id)

    def test_event_full(self):
        self.event.capacity = 1
        self.event.save(update_fields=['capacity'])
        Registration.objects.create(student=self.student, event=self.event)
        second_student = User.objects.create_user(
            username='second-student',
            password='test-password-123',
        )

        with self.assertRaises(EventFull):
            register_for_event(second_student, self.event.id)

    def test_registration_closed(self):
        self.event.registration_deadline = (
            timezone.now() - timedelta(minutes=1)
        )
        self.event.save(update_fields=['registration_deadline'])

        with self.assertRaises(RegistrationClosed):
            register_for_event(self.student, self.event.id)


class ApprovalServiceTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='approval-organizer',
            password='test-password-123',
        )
        self.event = Event.objects.create(
            title='Approval Service',
            description='Approval service test',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
        )

    def test_approve_event(self):
        event = approve_event(self.event.id)

        self.assertEqual(event.approval_status, ApprovalStatus.APPROVED)

    def test_reject_event(self):
        event = reject_event(self.event.id)

        self.assertEqual(event.approval_status, ApprovalStatus.REJECTED)

    def test_invalid_transition(self):
        approve_event(self.event.id)

        with self.assertRaises(InvalidTransition):
            reject_event(self.event.id)


class AttendanceServiceTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='attendance-organizer',
            password='test-password-123',
        )
        self.other_organizer = User.objects.create_user(
            username='other-organizer',
            password='test-password-123',
        )
        self.student = User.objects.create_user(
            username='attendance-student',
            password='test-password-123',
        )
        self.event = Event.objects.create(
            title='Attendance Service',
            description='Attendance service test',
            date=timezone.localdate() - timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )
        self.registration = Registration.objects.create(
            student=self.student,
            event=self.event,
        )

    def test_save_attendance(self):
        save_attendance(
            self.event.id,
            self.organizer,
            [self.registration.id],
        )

        self.registration.refresh_from_db()
        self.assertTrue(self.registration.attended)

    def test_wrong_organizer_cannot_save_attendance(self):
        with self.assertRaises(EventOwnershipRequired):
            save_attendance(
                self.event.id,
                self.other_organizer,
                [self.registration.id],
            )

    def test_attendance_unavailable_before_event(self):
        upcoming = Event.objects.create(
            title='Upcoming Attendance',
            description='Not started',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )

        with self.assertRaises(AttendanceUnavailable):
            save_attendance(
                upcoming.id,
                self.organizer,
                [self.registration.id],
            )


class EventManagementServiceTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='management-organizer',
            password='test-password-123',
        )

    def _form(self, title='Management Event', instance=None):
        form = EventForm(
            data={
                'title': title,
                'category': '',
                'description': 'Management service test',
                'date': (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                'time': '10:00',
                'end_time': '12:00',
                'venue': 'Hall',
                'capacity': '50',
                'registration_deadline': '',
            },
            instance=instance,
        )
        self.assertTrue(form.is_valid(), form.errors)
        return form

    def test_create_update_and_delete_event(self):
        event = create_event(self.organizer, self._form())

        self.assertEqual(event.organizer, self.organizer)
        self.assertEqual(
            event.approval_status,
            ApprovalStatus.PENDING,
        )

        update_event(
            event.id,
            self.organizer,
            self._form('Updated Event', instance=event),
        )
        event.refresh_from_db()
        self.assertEqual(event.title, 'Updated Event')

        delete_event(event.id, self.organizer)
        self.assertFalse(Event.objects.filter(pk=event.pk).exists())


class SelectorAndReportTest(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            username='selector-organizer',
            password='test-password-123',
        )
        self.student = User.objects.create_user(
            username='selector-student',
            password='test-password-123',
        )
        self.approved = Event.objects.create(
            title='Approved Selector',
            description='Approved',
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
            approval_status=ApprovalStatus.APPROVED,
        )
        self.pending = Event.objects.create(
            title='Pending Selector',
            description='Pending',
            date=timezone.localdate() + timedelta(days=2),
            time=time(10, 0),
            end_time=time(12, 0),
            venue='Hall',
            organizer=self.organizer,
        )

    def test_public_events_and_dashboard_stats(self):
        public = selectors.public_events(status=EventListStatus.UPCOMING)

        self.assertIn(self.approved, public)
        self.assertNotIn(self.pending, public)
        stats = selectors.dashboard_stats()
        self.assertEqual(stats['total_events'], 2)
        self.assertEqual(stats['pending_approval'], 1)

    def test_reports_service(self):
        registration = Registration.objects.create(
            student=self.student,
            event=self.approved,
            attended=True,
        )

        report = build_report_data()

        self.assertEqual(report['total'], 1)
        self.assertEqual(report['attended'], 1)
        self.assertEqual(report['events_with_registrations'], 1)
        self.assertEqual(registration.event, self.approved)
        