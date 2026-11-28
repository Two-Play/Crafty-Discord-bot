// The bot status and the server list.

import { $, getJson, showError } from './api.js';
import { renderServer } from './servers.js';

function formatDuration(seconds) {
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  if (days) return `${days}d ${hours}h`;
  if (hours) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

function renderBot(bot) {
  $('bot-connected').textContent = bot.connected ? 'connected' : 'disconnected';
  $('bot-user').textContent = bot.user || '–';
  $('bot-latency').textContent = bot.latency_ms === null ? '–' : `${bot.latency_ms} ms`;
  $('bot-guilds').textContent = bot.guilds;
  $('bot-uptime').textContent = formatDuration(bot.uptime_seconds);
  $('bot-autostop').textContent = bot.auto_stop ? `every ${formatDuration(bot.auto_stop)}` : 'off';
  $('version').textContent = bot.version;
}

function render(data) {
  renderBot(data.bot);
  showError('error', data.error);
  $('servers').replaceChildren(...data.servers.map(renderServer));
  $('empty').hidden = Boolean(data.error) || data.servers.length > 0;
  $('updated').textContent = `Updated ${new Date(data.updated).toLocaleTimeString()}`;
}

export async function refresh() {
  const button = $('refresh');
  button.disabled = true;
  try {
    render(await getJson('api/status'));
  } catch (error) {
    showError('error', `Could not load the status: ${error.message}`);
  } finally {
    button.disabled = false;
  }
}
