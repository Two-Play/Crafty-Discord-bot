// Renders one server card of the status page.

import { $ } from './api.js';

const DASH = '–';

const orDash = (value, format) => (value === null ? DASH : format(value));

function badge(server) {
  if (server.error) return ['error', 'unknown'];
  if (server.state === 'crashed') return ['error', 'crashed'];
  if (server.state) return ['busy', server.state];
  return server.running ? ['online', 'online'] : ['offline', 'offline'];
}

function players(server) {
  if (!server.running) return DASH;
  if (server.players === null) return 'unknown';
  return server.max_players ? `${server.players} / ${server.max_players}` : String(server.players);
}

export function renderServer(server) {
  const node = $('server-template').content.cloneNode(true);
  const text = (selector, value) => { node.querySelector(selector).textContent = value; };
  const [kind, label] = badge(server);

  text('.name', server.name);
  text('.badge', label);
  node.querySelector('.badge').classList.add(kind);
  text('.players', players(server));
  text('.version', server.version || DASH);
  text('.cpu', orDash(server.cpu, (cpu) => `${cpu}%`));
  text('.memory', orDash(server.memory, (memory) => `${memory} (${server.memory_percent}%)`));
  text('.address', server.address || DASH);
  text('.server-id', server.id);
  text('.player-names', server.error || server.player_names.join(', '));
  return node;
}
