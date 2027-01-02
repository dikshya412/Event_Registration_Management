import os
from datetime import time, timedelta

import allure
import pytest
from django.contrib.auth.models import User
from django.core import signing
from django.utils import timezone
from playwright.sync_api import Page, expect

from accounts.models import OrganizerRequest
from events.models import Category, Event, Registration

# Lets Playwright and the Django database work together
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"

PASSWORD = "Test-Pass-12345"


# ---------- Page object ----------

class LoginPage:

    def __init__(self, page: Page, url):
        self.page = page
        self.url = url

    def login(self, username, password=PASSWORD):
        self.page.goto(self.url + "/events/login/")
        self.page.locator("#username").fill(username)
        self.page.locator("#password").fill(password)
        self.page.get_by_role("button", name="Login").click()


# ---------- Test data ----------

@pytest.fixture
def student(db):
    return User.objects.create_user(username="mamta", password=PASSWORD)


@pytest.fixture
def organizer(db):
    user = User.objects.create_user(username="dikshya", password=PASSWORD)
    user.profile.role = "organizer"
    user.profile.save()
    return user


@pytest.fixture
def event(organizer):
    return Event.objects.create(
        title="Django Workshop",
        description="Learn testing",
        date=timezone.localdate() + timedelta(days=1),
        time=time(10, 0),
        end_time=time(12, 0),
        venue="Computer Lab",
        organizer=organizer,
    )


# ---------- Test cases ----------

@allure.feature("Login")
@allure.story("Valid login")
@allure.severity(allure.severity_level.CRITICAL)
def test_valid_login(page: Page, live_server, student):
    LoginPage(page, live_server.url).login("mamta")

    expect(page).to_have_url(live_server.url + "/events/")


@allure.feature("Login")
@allure.story("Invalid login")
def test_invalid_login(page: Page, live_server, student):
    LoginPage(page, live_server.url).login("mamta", "wrong")

    expect(page.get_by_role("alert")).to_contain_text("Invalid username or password.")


@allure.feature("Sign up")
@allure.story("Create a new account")
def test_signup(page: Page, live_server):
    page.goto(live_server.url + "/events/register/")
    page.locator("#id_username").fill("aruna")
    page.locator("#id_email").fill("aruna@example.com")
    page.locator("#id_password1").fill(PASSWORD)
    page.locator("#id_password2").fill(PASSWORD)
    page.get_by_label("Find and join events").check()
    page.get_by_role("button", name="Create Account").click()

    expect(page).to_have_url(live_server.url + "/events/")


@allure.feature("Events")
@allure.story("Search for an event")
def test_search_event(page: Page, live_server, event):
    page.goto(live_server.url + "/events/")
    page.locator("#f-search").fill("Django")
    page.get_by_role("button", name="Search", exact=True).click()

    expect(page.get_by_text("Django Workshop").first).to_be_visible()


@allure.feature("Registration")
@allure.story("Student registers for an event")
@allure.severity(allure.severity_level.CRITICAL)
def test_register_for_event(page: Page, live_server, student, event):
    LoginPage(page, live_server.url).login("mamta")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(f"{live_server.url}/events/{event.id}/")
    page.get_by_role("button", name="Register for event").click()

    expect(page.get_by_text("You are registered for this event.")).to_be_visible()


@allure.feature("Registration")
@allure.story("Student cancels a registration")
def test_cancel_registration(page: Page, live_server, student, event):
    Registration.objects.create(student=student, event=event)
    LoginPage(page, live_server.url).login("mamta")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(live_server.url + "/events/my-registrations/")
    page.on("dialog", lambda dialog: dialog.accept())   # click OK on the popup
    page.get_by_role("button", name="Cancel Registration").click()

    expect(page.get_by_text("No registered events yet")).to_be_visible()


@allure.feature("Ticket")
@allure.story("Student views the QR ticket")
def test_view_ticket(page: Page, live_server, student, event):
    Registration.objects.create(student=student, event=event)
    LoginPage(page, live_server.url).login("mamta")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(live_server.url + "/events/my-registrations/")
    page.get_by_role("link", name="View Ticket").click()

    expect(page.get_by_text("Show this code to the organizer")).to_be_visible()


@allure.feature("Organizer")
@allure.story("Organizer creates an event")
@allure.severity(allure.severity_level.CRITICAL)
def test_create_event(page: Page, live_server, organizer):
    LoginPage(page, live_server.url).login("dikshya")
    expect(page).to_have_url(live_server.url + "/events/")

    next_week = timezone.localdate() + timedelta(days=7)
    page.goto(live_server.url + "/events/create/")
    page.locator("#id_title").fill("Tech Seminar")
    page.locator("#id_description").fill("About AI")
    page.locator("#id_date").fill(next_week.isoformat())
    page.locator("#id_time").fill("10:00")
    page.locator("#id_end_time").fill("12:00")
    page.locator("#id_venue").fill("Hall A")
    page.get_by_role("button", name="Create Event").click()

    expect(page.get_by_text("Tech Seminar").first).to_be_visible()


@allure.feature("Organizer")
@allure.story("Student cannot create an event")
def test_student_cannot_create_event(page: Page, live_server, student):
    LoginPage(page, live_server.url).login("mamta")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(live_server.url + "/events/create/")

    expect(page).to_have_url(live_server.url + "/events/")


@allure.feature("Organizer")
@allure.story("Student requests organizer access")
def test_organizer_request(page: Page, live_server, student):
    LoginPage(page, live_server.url).login("mamta")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(live_server.url + "/accounts/organizer-request/")
    page.locator("#id_reason").fill("I run a college club")
    page.get_by_role("button", name="Submit Request").click()

    expect(page.get_by_text("submitted successfully")).to_be_visible()


@pytest.fixture
def admin(db):
    return User.objects.create_user(username="ranjana", password=PASSWORD, is_staff=True)


@allure.feature("Admin")
@allure.story("Admin approves an organizer request")
@allure.severity(allure.severity_level.CRITICAL)
def test_admin_approves_request(page: Page, live_server, admin, student):
    OrganizerRequest.objects.create(user=student, reason="I run a college club")
    LoginPage(page, live_server.url).login("ranjana")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(live_server.url + "/accounts/manage/")
    page.get_by_role("button", name="Approve").click()

    expect(page.get_by_text("Request from mamta was approved.")).to_be_visible()


@allure.feature("Admin")
@allure.story("Student cannot open the admin panel")
def test_student_cannot_open_admin_panel(page: Page, live_server, student):
    LoginPage(page, live_server.url).login("mamta")
    expect(page).to_have_url(live_server.url + "/events/")

    page.goto(live_server.url + "/accounts/manage/")

    expect(page).to_have_url(live_server.url + "/")


def open_as(page, live_server, username):
    """Log in and wait until the events page appears."""
    LoginPage(page, live_server.url).login(username)
    expect(page).to_have_url(live_server.url + "/events/")


@allure.feature("Login")
@allure.story("Logout")
def test_logout(page: Page, live_server, student):
    open_as(page, live_server, "mamta")

    page.locator(".user-menu summary").click()      # open the user menu
    page.get_by_role("button", name="Log out").click()

    expect(page.get_by_role("link", name="Log in", exact=True)).to_be_visible()


@allure.feature("Events")
@allure.story("Filter by category")
def test_filter_by_category(page: Page, live_server, event):
    event.category = Category.objects.create(name="Technology")
    event.save()

    page.goto(live_server.url + "/events/")
    page.locator("#f-category").select_option(label="Technology")
    page.get_by_role("button", name="Search", exact=True).click()

    expect(page.get_by_text("1 event found")).to_be_visible()


@allure.feature("Events")
@allure.story("Filter by status")
def test_filter_by_status(page: Page, live_server, event):
    page.goto(live_server.url + "/events/")
    page.locator("#f-status").select_option("Completed")   # our event is upcoming
    page.get_by_role("button", name="Search", exact=True).click()

    expect(page.get_by_text("0 events found")).to_be_visible()


@allure.feature("Events")
@allure.story("Filter full events")
def test_filter_full_events(page: Page, live_server, student, event):
    event.capacity = 1
    event.save()
    Registration.objects.create(student=student, event=event)

    page.goto(live_server.url + "/events/")
    page.locator("#f-avail").select_option("full")
    page.get_by_role("button", name="Search", exact=True).click()

    expect(page.get_by_text("1 event found")).to_be_visible()


@allure.feature("Events")
@allure.story("Filter by date")
def test_filter_by_date(page: Page, live_server, event):
    next_month = timezone.localdate() + timedelta(days=30)

    page.goto(live_server.url + "/events/")
    page.locator("#f-from").fill(next_month.isoformat())
    page.get_by_role("button", name="Search", exact=True).click()

    expect(page.get_by_text("0 events found")).to_be_visible()


@allure.feature("Profile")
@allure.story("Edit profile")
def test_edit_profile(page: Page, live_server, student):
    open_as(page, live_server, "mamta")

    page.goto(live_server.url + "/accounts/profile/")
    page.locator("#id_first_name").fill("Mamta")
    page.locator("#id_email").fill("mamta@example.com")
    page.get_by_role("button", name="Save changes").click()

    expect(page.get_by_text("Your profile was updated.")).to_be_visible()


@allure.feature("Profile")
@allure.story("Change password")
def test_change_password(page: Page, live_server, student):
    open_as(page, live_server, "mamta")

    page.goto(live_server.url + "/accounts/password/")
    page.locator("#id_old_password").fill(PASSWORD)
    page.locator("#id_new_password1").fill("New-Pass-67890")
    page.locator("#id_new_password2").fill("New-Pass-67890")
    page.locator("main button[type=submit]").click()

    expect(page).to_have_url(live_server.url + "/accounts/profile/")


@allure.feature("Organizer")
@allure.story("Open the dashboard")
def test_organizer_dashboard(page: Page, live_server, organizer, event):
    open_as(page, live_server, "dikshya")

    page.goto(live_server.url + "/accounts/organizer/dashboard/")

    expect(page.get_by_text("Django Workshop").first).to_be_visible()


@allure.feature("Organizer")
@allure.story("Edit an event")
def test_edit_event(page: Page, live_server, organizer, event):
    open_as(page, live_server, "dikshya")

    page.goto(f"{live_server.url}/events/{event.id}/")
    page.get_by_role("link", name="Edit Event").click()
    page.locator("#id_title").fill("Python Workshop")
    page.get_by_role("button", name="Save Changes").click()

    expect(page.get_by_text("Python Workshop").first).to_be_visible()


@allure.feature("Organizer")
@allure.story("Delete an event")
def test_delete_event(page: Page, live_server, organizer, event):
    open_as(page, live_server, "dikshya")

    page.goto(f"{live_server.url}/events/{event.id}/")
    page.get_by_role("link", name="Delete Event").click()
    page.get_by_role("button", name="Yes, Delete Event").click()

    expect(page).to_have_url(live_server.url + "/events/")
    expect(page.get_by_text("0 events found")).to_be_visible()


@pytest.fixture
def ongoing_registration(student, event):
    """Mamta is registered for an event that is running today."""
    event.date = timezone.localdate()
    event.time = time(0, 0)
    event.end_time = time(23, 59, 59)
    event.save()
    return Registration.objects.create(student=student, event=event)


@allure.feature("Attendance")
@allure.story("Organizer marks attendance")
def test_mark_attendance(page: Page, live_server, ongoing_registration):
    open_as(page, live_server, "dikshya")

    event_id = ongoing_registration.event.id
    page.goto(f"{live_server.url}/events/{event_id}/")
    page.get_by_role("link", name="View Attendees").click()
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Save Attendance").click()

    expect(page.get_by_role("checkbox")).to_be_checked()


@allure.feature("Attendance")
@allure.story("Organizer checks in a ticket")
def test_ticket_check_in(page: Page, live_server, ongoing_registration):
    open_as(page, live_server, "dikshya")

    # the same secret code that is stored inside the QR ticket
    token = signing.dumps(ongoing_registration.id, salt="ticket")
    page.goto(f"{live_server.url}/events/checkin/{token}/")

    expect(page.get_by_role("heading", name="Checked in")).to_be_visible()


@allure.feature("Admin")
@allure.story("Admin rejects an organizer request")
def test_admin_rejects_request(page: Page, live_server, admin, student):
    OrganizerRequest.objects.create(user=student, reason="I run a college club")
    open_as(page, live_server, "ranjana")

    page.goto(live_server.url + "/accounts/manage/")
    page.on("dialog", lambda dialog: dialog.accept())   # click OK on the popup
    page.get_by_role("button", name="Reject").click()

    expect(page.get_by_text("Request from mamta was rejected.")).to_be_visible()


@allure.feature("Admin")
@allure.story("Admin changes a user's role")
def test_admin_makes_organizer(page: Page, live_server, admin):
    User.objects.create_user(username="aruna", password=PASSWORD)
    open_as(page, live_server, "ranjana")

    page.goto(live_server.url + "/accounts/manage/users/?search=aruna")
    page.get_by_role("button", name="Make organizer").click()

    expect(page.get_by_text("aruna is now organizer.")).to_be_visible()
