from django.db import models


class ApprovalStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'


class EventStatus(models.TextChoices):
    UPCOMING = 'Upcoming', 'Upcoming'
    ONGOING = 'Ongoing', 'Ongoing'
    COMPLETED = 'Completed', 'Completed'
    UNSCHEDULED = 'Unscheduled', 'Unscheduled'


class EventListStatus(models.TextChoices):
    ALL = 'all', 'All'
    UPCOMING = 'Upcoming', 'Upcoming'
    ONGOING = 'Ongoing', 'Ongoing'
    COMPLETED = 'Completed', 'Completed'
    UNSCHEDULED = 'Unscheduled', 'Unscheduled'


class EventAvailability(models.TextChoices):
    OPEN = 'open', 'Seats available'
    FULL = 'full', 'Full'


class EventSort(models.TextChoices):
    SOONEST = 'soonest', 'Soonest first'
    LATEST = 'latest', 'Latest first'
    NEWEST = 'newest', 'Recently added'
    POPULAR = 'popular', 'Most popular'
