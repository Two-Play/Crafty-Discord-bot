// Entry point of the dashboard page: wires the controls and refreshes the sections periodically.

import { $ } from './api.js';
import { loadFlags } from './flags.js';
import { renderLogs } from './log-view.js';
import { loadLogs, setLogLevel } from './logs.js';
import { refresh } from './status.js';

const REFRESH_MS = 30000;
const LOG_REFRESH_MS = 5000;

function refreshAll() {
  refresh();
  loadFlags();
  loadLogs();
}

$('log-level').addEventListener('change', (event) => setLogLevel(event.target.value));
$('log-filter').addEventListener('change', renderLogs);
$('log-search').addEventListener('input', renderLogs);
$('refresh').addEventListener('click', refreshAll);

refreshAll();
setInterval(loadLogs, LOG_REFRESH_MS);
setInterval(() => { refresh(); loadFlags(); }, REFRESH_MS);
