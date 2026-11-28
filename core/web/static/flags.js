// The feature flag switches.

import { $, getJson, putJson, showError } from './api.js';
import { refresh } from './status.js';

let flagRequests = 0; // while a flag is being changed, a background reload must not reset the switches

function renderFlags(data) {
  $('flags-hint').hidden = data.editable;
  $('flags').replaceChildren(...data.flags.map((flag) => {
    const node = $('flag-template').content.cloneNode(true);
    node.querySelector('.flag-label').textContent = flag.label;
    node.querySelector('.flag-description').textContent = flag.description;
    const input = node.querySelector('input');
    input.checked = flag.enabled;
    input.disabled = !data.editable;
    input.setAttribute('aria-label', flag.label);
    input.addEventListener('change', () => setFlag(flag.name, input.checked, input));
    return node;
  }));
}

async function setFlag(name, enabled, input) {
  flagRequests += 1;
  input.disabled = true;
  try {
    renderFlags(await putJson(`api/flags/${encodeURIComponent(name)}`, { enabled }));
    showError('flags-error', null);
    refresh(); // the bot status shows the auto stop flag
  } catch (error) {
    input.checked = !enabled;
    input.disabled = false;
    showError('flags-error', `Could not change ${name}: ${error.message}`);
  } finally {
    flagRequests -= 1;
  }
}

export async function loadFlags() {
  if (flagRequests) return;
  try {
    const body = await getJson('api/flags');
    if (flagRequests) return;
    showError('flags-error', null);
    renderFlags(body);
  } catch (error) {
    showError('flags-error', `Could not load the feature flags: ${error.message}`);
  }
}
