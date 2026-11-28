// Helpers to find elements and to call the JSON API of the bot.

export const $ = (id) => document.getElementById(id);

// Built from location.origin, which never contains credentials: fetch() refuses relative URLs when the
// page was opened as http://user:password@host/.
const url = (path) => new URL(path, location.origin + location.pathname).href;

async function request(path, options = {}) {
  const response = await fetch(url(path), { cache: 'no-store', ...options });
  const body = await response.json().catch(() => null);
  if (!response.ok || body === null) throw new Error(body?.error || `HTTP ${response.status}`);
  return body;
}

export const getJson = (path) => request(path);

// The X-Crafty-Bot header protects the changes against CSRF, see core/web/security.py.
export const putJson = (path, data) => request(path, {
  method: 'PUT',
  headers: { 'Content-Type': 'application/json', 'X-Crafty-Bot': '1' },
  body: JSON.stringify(data),
});

export function showError(id, message) {
  const node = $(id);
  node.hidden = !message;
  node.textContent = message || '';
}
