from django.shortcuts import render

from ..permissions import staff_only
from .. import selectors
from .reports import report_context


@staff_only
def admin_dashboard(request):
    """Render the staff dashboard."""
    context = {
        'stats': selectors.dashboard_stats(),
        'pending_events': selectors.pending_events(),
        'pending_organizer_requests': (
            selectors.pending_organizer_requests()
        ),
        'chart_data': selectors.chart_data(),
    }
    context.update(report_context(request))
    return render(request, 'events/admin_dashboard.html', context)
