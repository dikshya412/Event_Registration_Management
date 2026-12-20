(() => {
    const root = document.documentElement;
    const saved = localStorage.getItem('campusconnect-theme');
    const preferred = window.matchMedia('(prefers-color-scheme: dark)').matches
        ? 'dark'
        : 'light';
    root.dataset.theme = saved || preferred;

    document.addEventListener('DOMContentLoaded', () => {
        const toggles = document.querySelectorAll('[data-theme-toggle]');
        toggles.forEach((toggle) => {
            const updateLabel = () => {
                toggle.textContent = root.dataset.theme === 'dark'
                    ? 'Light mode'
                    : 'Dark mode';
                toggle.setAttribute(
                    'aria-label',
                    `Switch to ${root.dataset.theme === 'dark' ? 'light' : 'dark'} mode`
                );
            };
            updateLabel();
            toggle.addEventListener('click', () => {
                root.dataset.theme = root.dataset.theme === 'dark'
                    ? 'light'
                    : 'dark';
                localStorage.setItem(
                    'campusconnect-theme',
                    root.dataset.theme
                );
                updateLabel();
            });
        });
    });
})();
