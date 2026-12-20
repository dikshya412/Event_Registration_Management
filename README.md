# CampusConnect - Event Registration Management System

CampusConnect is a Django-based event registration and management system for
Kailali Multiple Campus. It supports students, organizers, and staff users in
one application with a shared SQLite database.

## Major Features

### Student and Public Experience

- Public homepage with upcoming and ongoing approved events
- Event search and filtering by category, date, availability, and lifecycle status
- Event detail pages with venue, schedule, registration deadline, and seat availability
- User registration and login
- Event registration with capacity enforcement
- Personal registration list and registration cancellation
- Responsive CampusConnect interface

### Organizer Experience

- Organizer access request workflow
- Organizer dashboard with event, registration, and completion statistics
- Event creation, editing, deletion, and attendee management
- Attendance marking for started or completed events
- Organizer visibility of their own pending or rejected events
- Event submission enters an administrator approval queue

### Staff Administration

- Staff-only dashboard at `/admin-dashboard/`
- Dynamic statistics for:
  - Total events
  - Total registrations
  - Upcoming events
  - Ongoing events
  - Completed events
  - Pending event approvals
- Secure POST-based event approve/reject actions
- Pending organizer request approval/rejection actions
- Links to Django admin pages for users, events, categories, and registrations
- Responsive navigation and mobile layout
- Django messages for approval, rejection, and error feedback

### Analytics and Reports

- Registrations by category bar chart
- Registrations over the latest 30 days line chart
- Top five events by registration count horizontal bar chart
- Date-range report filtering
- Total registrations
- Event participation count
- Attendance count and attendance rate
- Category-wise registration statistics
- Most popular event statistics

Charts use Chart.js and receive database-generated data through Django's
`json_script` serialization.

## Technology

- Python 3
- Django 6.1
- SQLite
- HTML5 and CSS3
- JavaScript
- Chart.js
- Django authentication and admin framework
- django-ckeditor-5 for rich event descriptions
- nh3 for strict HTML sanitization
- Pillow for django-ckeditor-5 support

No additional Python package is required for the dashboard analytics.

## Project Structure

```text
CampusConnect/
|-- ERS/
|   |-- settings.py
|   |-- urls.py
|   `-- accounts/
|       |-- models.py
|       |-- views.py
|       |-- admin.py
|       |-- services.py
|       `-- templates/
|-- events/
|   |-- models.py
|   |-- views/
|   |-- admin_views/
|   |-- selectors.py
|   |-- permissions.py
|   |-- middleware.py
|   |-- sanitizers.py
|   |-- services/
|   |-- forms.py
|   |-- urls.py
|   |-- tests.py
|   |-- migrations/
|   |-- static/events/
|   `-- templates/
|       |-- layouts/
|       |-- components/
|       `-- events/
|-- manage.py
|-- requirements.txt
`-- README.md
```

## Setup

Run these commands from the project root on Windows.

### 1. Create and activate a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```cmd
venv\Scripts\activate.bat
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Apply database migrations

```powershell
python manage.py migrate
```

The `events.0008_event_approval_status` migration marks existing events as
approved, while newly created events default to pending approval.

### 4. Create a staff account

```powershell
python manage.py createsuperuser
```

The account must have staff privileges to access `/admin-dashboard/`.

### 5. Run the development server

```powershell
python manage.py runserver 127.0.0.1:8000
```

For environment-specific settings, copy `.env.example` and export the values
in your shell. The application uses `os.environ` with safe development
defaults:

```text
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

## Main URLs

| URL | Purpose |
| --- | --- |
| `/` | Public homepage |
| `/events/` | Public event listing and filters |
| `/events/register/` | Student registration |
| `/events/login/` | Login |
| `/accounts/organizer-request/` | Submit organizer access request |
| `/accounts/organizer/dashboard/` | Organizer dashboard |
| `/admin-dashboard/` | Staff administration dashboard |
| `/admin/` | Django administration |

Staff users are redirected from public/student pages to `/admin-dashboard/`.
Staff may access `/admin-dashboard/`, `/admin/`, login/logout, static/media
URLs, and event detail pages for moderation previews.

## User Roles

### Student

- Registers for approved events
- Cancels registrations
- Requests organizer access
- Views personal registration history

### Organizer

- Creates events
- Edits and deletes owned events
- Views attendees
- Marks attendance
- Sees pending and rejected event approval states

### Staff

- Approves or rejects event submissions
- Approves or rejects organizer requests
- Views dashboard statistics and reports
- Uses Django admin for detailed data management

## Approval Workflow

1. An organizer creates an event.
2. The event receives `approval_status='pending'`.
3. The event is hidden from public event lists and registration.
4. A staff user approves or rejects it from `/admin-dashboard/`.
5. Approved events become public and available for registration.
6. Rejected events remain visible only to their organizer and staff.

Existing events are migrated to the approved state so prior data remains
visible.

## Rich Text and Sanitization

- Event descriptions use django-ckeditor-5 with a toolbar limited to
  headings, emphasis, links, lists, quotes, alignment, horizontal lines,
  undo, and redo.
- Raw HTML source and media upload controls are not exposed.
- `events/sanitizers.py` uses nh3 with a strict allowlist.
- Allowed tags include paragraphs, line breaks, headings, emphasis,
  lists, quotes, links, and horizontal lines.
- Links are forced to use `rel="noopener noreferrer"`.
- Event descriptions are sanitized on model save.
- The `rich_text` template filter renders sanitized HTML inside `.prose`.
- Event cards use `plain_text_excerpt` to strip HTML and produce a readable
  plain-text summary.

## Validation and Tests

Run Django checks and tests with:

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```

The test suite covers event approval defaults, public visibility, staff-only
approval, organizer access to pending details, dashboard rendering, and
organizer-request role changes.

## Security and Data Notes

- Staff-only dashboard access uses Django's `staff_member_required`.
- Approval and rejection endpoints require POST and CSRF tokens.
- Event and organizer-request state changes use database transactions.
- Public event registration is restricted to approved events.
- Passwords are stored using Django's password hashing.
- SQLite is suitable for development and small deployments.
- `DEBUG=True`, `ALLOWED_HOSTS=[]`, and the development `SECRET_KEY` are
  development settings and must be replaced for production.

## Current Improvements Needed

### High Priority

- Move database configuration, email settings, and remaining secrets to
  environment variables.
- Set `DEBUG=False`, configure `ALLOWED_HOSTS`, HTTPS, secure cookies, and
  production static-file handling before deployment.
- Add explicit database constraints for valid approval transitions.
- Add audit history showing who approved or rejected events and requests.
- Add server-side validation for report date ranges and invalid date ordering.
- Add automated tests for organizer-request dashboard actions and rejected
  event behavior.

### Functional Improvements

- Add email notifications for event approval, rejection, and organizer
  requests.
- Add pagination or "Review All" pages for pending events and organizer requests.
- Add event approval comments or rejection reasons.
- Add export options for reports, such as CSV or PDF.
- Add organizer or student profile editing.
- Add event image uploads and richer event descriptions.
- Add event reminder and registration confirmation emails.
- Add waitlists or automatic capacity management.
- Add calendar export and iCalendar integration.

### User Experience Improvements

- Improve dashboard empty states and loading feedback.
- Add confirmation dialogs before destructive approval/rejection actions.
- Add accessible chart summaries and keyboard-friendly navigation.
- Improve mobile table behavior with sticky headers and clearer labels.
- Add date labels and better formatting to chart axes.
- Add dark-mode support and configurable campus branding.

### Performance and Architecture Improvements

- Replace the development server with a production WSGI/ASGI server.
- Move from SQLite to PostgreSQL for production concurrency and scaling.
- Cache expensive dashboard statistics and reports.
- Add database indexes for common report and filtering queries.
- Use background tasks for email and report generation.
- Split large views and templates into smaller reusable components.
- Add API endpoints if a mobile or separate frontend is planned.
- Add centralized logging and error monitoring.

## Maintenance Notes

- The application uses `ERS.accounts` as the account app package.
- `Event.status` represents lifecycle timing: Upcoming, Ongoing, Completed, or
  Unscheduled.
- `Event.approval_status` represents moderation: pending, approved, or rejected.
- Public listings and registration require approved events.
- The organizer dashboard intentionally includes the organizer's own pending
  and rejected events.
- Public and organizer templates use `layouts/base_public.html`.
- Staff dashboard templates use `layouts/base_admin.html`.
- The design system lives in `events/static/events/css/` and uses tokens,
  base, components, layout, and page-specific CSS files.

## License

Add a license file before distributing or publishing this project publicly.
