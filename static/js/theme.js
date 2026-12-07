// 3- Dark mode switch
// ("light" or "dark"), so switching themes only means changing that one attribute.
// The choice is saved in localStorage so it is remembered the next time the site is opened.
(function () {
  const root = document.documentElement;
  const toggle = document.getElementById('themeToggle');
  const icon = document.getElementById('themeIcon');

  function applyTheme(theme) {
    root.setAttribute('data-bs-theme', theme);
    toggle.checked = theme === 'dark';
    icon.className = theme === 'dark' ? 'bi bi-moon-stars-fill' : 'bi bi-sun-fill';
    try {
      localStorage.setItem('theme', theme);
    } catch (e) {
      // localStorage can be blocked (private browsing) butthe switch still works for this visit
    }
  }

  // match the switch to the theme that base.html already set before the page was drawn
  applyTheme(root.getAttribute('data-bs-theme') === 'dark' ? 'dark' : 'light');

  toggle.addEventListener('change', function () {
    applyTheme(toggle.checked ? 'dark' : 'light');
  });
})();
