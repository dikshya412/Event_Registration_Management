"""All business rules, tested in a real browser with Playwright."""
from datetime import timedelta

import allure
import pytest
from django.core import signing
from django.utils import timezone
from playwright.sync_api import Page, expect

from accounts.models import OrganizerRequest
from django.contrib.auth.models import User
from events.models import Registration
# reuse the users, event and login helper from tests.py
from events.tests import (PASSWORD, event, ongoing_registration, open_as,
                          organizer, student)


@pytest.fixture
def registration(student, event):
    return Registration.objects.create(student=student, event=event)


@allure.feature("Rules")
def test_no_second_pending_request(page: Page, live_server, student):
    OrganizerRequest.objects.create(user=student, reason="Club")
    open_as(page, live_server, "mamta")
    page.goto(live_server.url + "/accounts/organizer-request/")
    expect(page.get_by_text("already have a pending")).to_be_visible()


@allure.feature("Rules")
def test_no_duplicate_registration(page: Page, live_server, registration):
    open_as(page, live_server, "mamta")
    page.goto(f"{live_server.url}/events/{registration.event.id}/")
    expect(page.get_by_text("You are registered for this event.")).to_be_visible()
    expect(page.get_by_role("button", name="Register for event")).to_have_count(0)


@allure.feature("Rules")
def test_full_event_blocked(page: Page, live_server, student, organizer, event):
    event.capacity = 1
    event.save()
    Registration.objects.create(student=organizer, event=event)
    open_as(page, live_server, "mamta")
    page.goto(f"{live_server.url}/events/{event.id}/")
    expect(page.get_by_role("button", name="Register for event")).to_have_count(0)


@allure.feature("Rules")
def test_past_deadline_blocked(page: Page, live_server, student, event):
    event.registration_deadline = timezone.now() - timedelta(hours=1)
    event.save()
    open_as(page, live_server, "mamta")
    page.goto(f"{live_server.url}/events/{event.id}/")
    expect(page.get_by_role("button", name="Register for event")).to_have_count(0)


@allure.feature("Rules")
def test_forged_ticket_shows_404(page: Page, live_server, organizer):
    open_as(page, live_server, "dikshya")
    response = page.goto(live_server.url + "/events/checkin/fake-token/")
    assert response.status == 404


@allure.feature("Rules")
def test_student_cannot_check_in(page: Page, live_server, registration):
    open_as(page, live_server, "mamta")
    token = signing.dumps(registration.id, salt="ticket")
    response = page.goto(f"{live_server.url}/events/checkin/{token}/")
    assert response.status == 403


@allure.feature("Rules")
def test_bad_filter_value(page: Page, live_server, event):
    response = page.goto(live_server.url + "/events/?category=abc")
    assert response.status == 200
    expect(page.get_by_text("Django Workshop").first).to_be_visible()


@allure.feature("Known bugs")
def test_cannot_cancel_after_start(page: Page, live_server, registration):
    registration.event.date = timezone.localdate() - timedelta(days=1)
    registration.event.save()
    open_as(page, live_server, "mamta")
    page.goto(live_server.url + "/events/my-registrations/")
    expect(page.get_by_role("button", name="Cancel Registration")).to_have_count(0)


def forged_post(page, url, **data):
    """Send a POST the page never offers, using the user's own CSRF token."""
    token = [c for c in page.context.cookies() if c["name"] == "csrftoken"][0]["value"]
    data["csrfmiddlewaretoken"] = token
    with page.expect_navigation() as navigation:
        page.evaluate("""([url, data]) => {
            const form = document.createElement('form');
            form.method = 'post';
            form.action = url;
            for (const [name, value] of Object.entries(data)) {
                const input = document.createElement('input');
                input.name = name;
                input.value = value;
                form.appendChild(input);
            }
            document.body.appendChild(form);
            form.submit();
        }""", [url, data])
    return navigation.value


def make_user(username, role="student"):
    user = User.objects.create_user(username=username, password=PASSWORD)
    user.profile.role = role
    user.profile.save()
    return user


def check_in_url(live_server, registration):
    token = signing.dumps(registration.id, salt="ticket")
    return f"{live_server.url}/events/checkin/{token}/"


@allure.feature("Rules")
def test_capacity_below_registrations(page: Page, live_server, registration, organizer):
    Registration.objects.create(student=make_user("aruna"), event=registration.event)
    open_as(page, live_server, "dikshya")
    page.goto(f"{live_server.url}/events/{registration.event.id}/edit/")
    page.locator("#id_capacity").fill("1")
    page.get_by_role("button", name="Save Changes").click()
    expect(page).to_have_url(f"{live_server.url}/events/{registration.event.id}/edit/")
    registration.event.refresh_from_db()
    assert registration.event.capacity != 1


@allure.feature("Rules")
def test_cannot_cancel_others(page: Page, live_server, registration):
    make_user("aruna")
    open_as(page, live_server, "aruna")
    url = f"{live_server.url}/events/registration/{registration.id}/cancel/"
    assert forged_post(page, url).status == 404
    assert Registration.objects.filter(id=registration.id).exists()


@allure.feature("Rules")
def test_other_organizer_cannot_mark(page: Page, live_server, ongoing_registration):
    make_user("aruna", "organizer")
    open_as(page, live_server, "aruna")
    page.goto(f"{live_server.url}/events/event/{ongoing_registration.event.id}/attendees/")
    expect(page.get_by_text("You are not allowed to view")).to_be_visible()


@allure.feature("Rules")
def test_no_attendance_before_start(page: Page, live_server, registration, organizer):
    open_as(page, live_server, "dikshya")
    page.goto(f"{live_server.url}/events/event/{registration.event.id}/attendees/")
    expect(page.get_by_role("button", name="Save Attendance")).to_have_count(0)


@allure.feature("Rules")
def test_other_organizer_cannot_check_in(page: Page, live_server, registration):
    make_user("aruna", "organizer")
    open_as(page, live_server, "aruna")
    assert page.goto(check_in_url(live_server, registration)).status == 403


@allure.feature("Rules")
def test_repeat_scan(page: Page, live_server, ongoing_registration):
    open_as(page, live_server, "dikshya")
    page.goto(check_in_url(live_server, ongoing_registration))
    page.reload()                      # scan the same ticket again
    expect(page.get_by_text("lready checked in").first).to_be_visible()


@allure.feature("Rules")
def test_forged_approval(page: Page, live_server, student):
    request = OrganizerRequest.objects.create(user=student, reason="Club")
    open_as(page, live_server, "mamta")
    forged_post(page, f"{live_server.url}/accounts/manage/requests/{request.id}/review/",
                action="approve")
    request.refresh_from_db()
    assert request.status == "pending"


@allure.feature("Rules")
def test_forged_role_change(page: Page, live_server, student):
    open_as(page, live_server, "mamta")
    forged_post(page, f"{live_server.url}/accounts/manage/users/{student.id}/role/",
                role="organizer")
    student.profile.refresh_from_db()
    assert student.profile.role == "student"


@allure.feature("Rules")
def test_sort_latest(page: Page, live_server, event):
    title, date = event.title, event.date
    event.pk = None                    # make a copy of the event
    event.title, event.date = "Later Event", date + timedelta(days=30)
    event.save()
    page.goto(live_server.url + "/events/?sort=latest")
    text = page.locator("body").inner_text()
    assert text.index("Later Event") < text.index(title)


@allure.feature("Known bugs")
def test_duplicate_email(page: Page, live_server, student):
    student.email = "same@example.com"
    student.save()
    page.goto(live_server.url + "/events/register/")
    page.locator("#id_username").fill("aruna")
    page.locator("#id_email").fill("same@example.com")
    page.locator("#id_password1").fill(PASSWORD)
    page.locator("#id_password2").fill(PASSWORD)
    page.get_by_label("Find and join events").check()
    page.get_by_role("button", name="Create Account").click()
    expect(page).to_have_url(live_server.url + "/events/register/")


@allure.feature("Known bugs")
def test_completed_event_message(page: Page, live_server, registration, organizer):
    registration.event.date = timezone.localdate() - timedelta(days=1)
    registration.event.save()
    open_as(page, live_server, "dikshya")
    page.goto(check_in_url(live_server, registration))
    expect(page.get_by_text("has not started yet")).to_have_count(0)
