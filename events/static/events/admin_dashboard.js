(() => {
    const sidebarToggle = document.getElementById('admin-sidebar-toggle');
    const sidebar = document.querySelector('.admin-sidebar');
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', () => {
            const open = sidebar.classList.toggle('open');
            sidebarToggle.setAttribute(
                'aria-expanded',
                open ? 'true' : 'false'
            );
        });
    }

    const dialog = document.getElementById('confirm-dialog');
    let pendingForm = null;
    document.querySelectorAll('[data-confirm-action]').forEach((form) => {
        form.addEventListener('submit', (event) => {
            event.preventDefault();
            pendingForm = form;
            if (dialog) {
                dialog.querySelector('[data-confirm-title]').textContent =
                    form.dataset.confirmTitle || 'Confirm action';
                dialog.querySelector('[data-confirm-text]').textContent =
                    form.dataset.confirmText || 'Are you sure?';
                dialog.showModal();
            } else {
                form.submit();
            }
        });
    });

    if (dialog) {
        dialog.querySelector('[data-confirm-cancel]').addEventListener(
            'click',
            () => dialog.close()
        );
        dialog.querySelector('[data-confirm-submit]').addEventListener(
            'click',
            () => {
                if (pendingForm) {
                    pendingForm.submit();
                }
            }
        );
    }

    const chartElement = document.getElementById(
        'admin-dashboard-chart-data'
    );
    if (!chartElement || typeof Chart === 'undefined') {
        return;
    }

    const chartData = JSON.parse(chartElement.textContent);
    const styles = getComputedStyle(document.documentElement);
    const teal = styles.getPropertyValue('--color-accent').trim();
    const orange = '#f2a900';
    const grid = styles.getPropertyValue('--color-border').trim();
    const text = styles.getPropertyValue('--color-text').trim();

    Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
    Chart.defaults.color = text;
    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
            x: { grid: { color: grid }, ticks: { color: text } },
            y: {
                beginAtZero: true,
                grid: { color: grid },
                ticks: { precision: 0, color: text },
            },
        },
    };

    new Chart(document.getElementById('category-chart'), {
        type: 'bar',
        data: {
            labels: chartData.category.labels,
            datasets: [{
                label: 'Registrations',
                data: chartData.category.values,
                backgroundColor: teal,
                borderRadius: 6,
            }],
        },
        options: commonOptions,
    });

    new Chart(document.getElementById('daily-chart'), {
        type: 'line',
        data: {
            labels: chartData.daily.labels,
            datasets: [{
                label: 'Registrations',
                data: chartData.daily.values,
                borderColor: teal,
                backgroundColor: `${teal}33`,
                fill: true,
                tension: 0.35,
            }],
        },
        options: commonOptions,
    });

    new Chart(document.getElementById('top-events-chart'), {
        type: 'bar',
        data: {
            labels: chartData.top_events.labels,
            datasets: [{
                label: 'Registrations',
                data: chartData.top_events.values,
                backgroundColor: orange,
                borderRadius: 6,
            }],
        },
        options: {
            ...commonOptions,
            indexAxis: 'y',
            scales: {
                x: {
                    beginAtZero: true,
                    grid: { color: grid },
                    ticks: { precision: 0, color: text },
                },
                y: { grid: { display: false }, ticks: { color: text } },
            },
        },
    });
})();
