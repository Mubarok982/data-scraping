// importing Hummingbird also wires up every data-bs-* component on the page
import '@hummingbirdui/hummingbird';

/* ---------- Light / dark mode ---------- */

const THEME_KEY = 'theme';
const THEMES = { LIGHT: 'light', DARK: 'dark', SYSTEM: 'system' };

const getSystemTheme = () => (window.matchMedia('(prefers-color-scheme: dark)').matches ? THEMES.DARK : THEMES.LIGHT);
const getStoredTheme = () => localStorage.getItem(THEME_KEY) ?? THEMES.SYSTEM;
const resolveTheme = (theme) => (theme === THEMES.SYSTEM ? getSystemTheme() : theme);

const applyTheme = (theme) => {
  document.documentElement.classList.toggle('dark', resolveTheme(theme) === THEMES.DARK);
};

const toggleTheme = () => {
  const next = resolveTheme(getStoredTheme()) === THEMES.DARK ? THEMES.LIGHT : THEMES.DARK;
  localStorage.setItem(THEME_KEY, next);
  applyTheme(next);
};

applyTheme(getStoredTheme());

// follow the OS preference while the user hasn't picked a mode
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
  if (getStoredTheme() === THEMES.SYSTEM) applyTheme(THEMES.SYSTEM);
});

document.addEventListener('click', (event) => {
  if (event.target.closest('[data-theme-toggle-btn]')) toggleTheme();
});

/* ---------- Demo links ---------- */

// placeholder links (href="#") shouldn't jump to the top of the page
document.addEventListener('click', (event) => {
  if (event.target.closest('a[href="#"]')) event.preventDefault();
});

/* ---------- Password visibility ---------- */

// <button data-password-toggle="#inputId"> shows/hides the password; icons swap via [data-visible]
document.addEventListener('click', (event) => {
  const button = event.target.closest('[data-password-toggle]');
  if (!button) return;
  const input = document.querySelector(button.dataset.passwordToggle);
  const visible = input.type === 'password';
  input.type = visible ? 'text' : 'password';
  button.toggleAttribute('data-visible', visible);
  button.setAttribute('aria-label', visible ? 'Hide password' : 'Show password');
});
