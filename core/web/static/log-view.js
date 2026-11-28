// The list of log entries, with the level filter and the search.

import { $ } from './api.js';

export const MAX_LOG_ENTRIES = 1000;
const LEVEL_ORDER = { DEBUG: 10, INFO: 20, WARNING: 30, ERROR: 40, CRITICAL: 50 };
const SCROLL_SLACK = 40; // pixels from the bottom that still count as "at the bottom"

export const logState = { entries: [], lastId: 0, level: null };

function logEntryNode(entry) {
  const row = document.createElement('div');
  row.className = `log-entry level-${entry.level.toLowerCase()}`;
  const cell = (className, text) => {
    const span = document.createElement('span');
    span.className = className;
    span.textContent = text;
    row.append(span);
    return span;
  };
  cell('log-time', new Date(entry.time).toLocaleTimeString());
  cell('log-level', entry.level);
  cell('log-logger', entry.logger).title = entry.logger;
  cell('log-message', entry.message);
  return row;
}

function matchesSearch(entry, search) {
  return entry.message.toLowerCase().includes(search) || entry.logger.toLowerCase().includes(search);
}

function logMatchesFilter(entry) {
  const minLevel = LEVEL_ORDER[$('log-filter').value];
  const search = $('log-search').value.trim().toLowerCase();
  return (LEVEL_ORDER[entry.level] || 0) >= minLevel && matchesSearch(entry, search);
}

function showEmptyLogs(box) {
  const empty = document.createElement('p');
  empty.className = 'logs-empty';
  empty.textContent = logState.entries.length ? 'No log entries match the filter.' : 'No log entries yet.';
  box.replaceChildren(empty);
}

// Rebuilds the whole list, for a changed filter or search.
export function renderLogs() {
  const box = $('logs');
  const visible = logState.entries.filter(logMatchesFilter);
  if (visible.length) box.replaceChildren(...visible.map(logEntryNode));
  else showEmptyLogs(box);
  box.scrollTop = box.scrollHeight;
}

function addRows(box, entries) {
  box.querySelector('.logs-empty')?.remove();
  box.append(...entries.map(logEntryNode));
  while (box.childElementCount > MAX_LOG_ENTRIES) box.firstElementChild.remove();
}

// Adds new entries below the existing ones, which keeps the scroll position and any text selection.
export function appendLogs(entries) {
  const box = $('logs');
  const atBottom = box.scrollHeight - box.scrollTop - box.clientHeight < SCROLL_SLACK;
  const visible = entries.filter(logMatchesFilter);
  if (visible.length) addRows(box, visible);
  else if (!box.childElementCount) showEmptyLogs(box);
  if (atBottom) box.scrollTop = box.scrollHeight;
}
