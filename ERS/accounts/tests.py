from django.contrib.auth.models import User
from django.test import TestCase

from .models import OrganizerRequest
from .services import approve_organizer_request


class OrganizerRequestServiceTest(TestCase):
    def test_approval_changes_profile_role(self):
        user = User.objects.create_user(
            username='future-organizer',
            password='test-password-123',
        )
        organizer_request = OrganizerRequest.objects.create(
            user=user,
            reason='I organize campus events.',
        )

        approved = approve_organizer_request(organizer_request)

        self.assertTrue(approved)
        organizer_request.refresh_from_db()
        user.profile.refresh_from_db()
        self.assertEqual(organizer_request.status, 'approved')
        self.assertEqual(user.profile.role, 'organizer')
