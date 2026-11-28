// Loads the log entries and changes the log level of the bot.

import { $, getJson, putJson, showError } from './api.js';
import { MAX_LOG_ENTRIES, appendLogs, logState } from './log-view.js';

const LEVEL_HINTS = {
  true: 'Changing the log level lasts until the bot restarts, then LOG_LEVEL applies again. '
    + 'Libraries never log below INFO.',
  false: 'Set WEB_PASSWORD to change the log level here.',
};

function renderLogLevel(data) {
  const select = $('log-level');
  if (!select.options.length) select.replaceChildren(...data.levels.map((level) => new Option(level, level)));
  if (document.activeElement !== select) select.value = data.level;
  select.disabled = !data.editable;
  logState.level = data.level;
  $('log-level-hint').textContent = LEVEL_HINTS[Boolean(data.editable)];
}

function startOver() {
  logState.entries = [];
  logState.lastId = 0;
  $('logs').replaceChildren();
}

function addEntries(entries) {
  logState.entries = logState.entries.concat(entries).slice(-MAX_LOG_ENTRIES);
  if (entries.length) logState.lastId = entries[entries.length - 1].id;
  appendLogs(entries);
}

export async function loadLogs() {
  const after = logState.lastId;
  try {
    const body = await getJson(`api/logs?after=${after}`);
    showError('logs-error', null);
    renderLogLevel(body);
    if (body.last_id < after) {
      // The bot restarted and numbers its log entries from 1 again.
      startOver();
      loadLogs();
    } else if (body.entries.length || !$('logs').childElementCount) {
      addEntries(body.entries);
    }
  } catch (error) {
    showError('logs-error', `Could not load the logs: ${error.message}`);
  }
}

export async function setLogLevel(level) {
  const select = $('log-level');
  select.disabled = true;
  try {
    logState.level = (await putJson('api/log-level', { level })).level;
    showError('logs-error', null);
    loadLogs();
  } catch (error) {
    select.value = logState.level;
    showError('logs-error', `Could not change the log level: ${error.message}`);
  } finally {
    select.disabled = false;
  }
}
