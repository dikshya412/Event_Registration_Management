import datetime
from typing import Any

from .. import selectors


def build_report_data(
    date_from: datetime.date | None = None,
    date_to: datetime.date | None = None,
) -> dict[str, Any]:
    """Build report data from database selectors."""
    return selectors.report_data(date_from, date_to)
