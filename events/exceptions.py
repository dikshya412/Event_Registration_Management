class CampusConnectError(Exception):
    """Base exception for expected domain failures."""


class EventFull(CampusConnectError):
    """Raised when an event has no remaining capacity."""


class RegistrationClosed(CampusConnectError):
    """Raised when registration is closed for an event."""


class AlreadyRegistered(CampusConnectError):
    """Raised when a user already registered for an event."""


class RegistrationNotFound(CampusConnectError):
    """Raised when a registration is not owned by the current user."""


class InvalidTransition(CampusConnectError):
    """Raised when an approval transition is no longer valid."""


class EventNotFound(CampusConnectError):
    """Raised when an event cannot be used for the requested operation."""


class EventOwnershipRequired(CampusConnectError):
    """Raised when a user does not own the requested event."""


class AttendanceUnavailable(CampusConnectError):
    """Raised when attendance cannot be recorded yet."""


class StaffCannotRegister(CampusConnectError):
    """Raised when a staff user attempts event registration."""
