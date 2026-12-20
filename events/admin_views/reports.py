from django.contrib import messages

from ..forms import ReportRangeForm
from ..services import build_report_data


def report_context(request) -> dict:
    """Build report context for dashboard requests."""
    form = ReportRangeForm(request.GET)
    date_from_value = request.GET.get('date_from', '')
    date_to_value = request.GET.get('date_to', '')

    if not form.is_valid():
        messages.error(
            request,
            'Enter valid report dates with the start date on or before the end date.',
        )
        return {
            'reports': build_report_data(),
            'report_date_from': date_from_value,
            'report_date_to': date_to_value,
        }

    return {
        'reports': build_report_data(
            form.cleaned_data.get('date_from'),
            form.cleaned_data.get('date_to'),
        ),
        'report_date_from': date_from_value,
        'report_date_to': date_to_value,
    }
