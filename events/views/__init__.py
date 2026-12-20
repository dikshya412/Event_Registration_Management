from .public import (
    event_detail,
    event_list,
    home,
    register,
    user_login,
    user_logout,
)
from .student import (
    cancel_registration,
    event_register,
    my_registrations,
)
from .organizer import (
    event_attendees,
    event_create,
    event_delete,
    event_update,
)

__all__ = [
    'cancel_registration',
    'event_attendees',
    'event_create',
    'event_delete',
    'event_detail',
    'event_list',
    'event_register',
    'event_update',
    'home',
    'my_registrations',
    'register',
    'user_login',
    'user_logout',
]
