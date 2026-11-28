# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A Discord bot (discord.py) that controls Minecraft servers managed by Crafty Controller 4 through its REST API (`/api/v2/...`). The version is set in `core/__init__.py` (`__version__`). Python 3.10+ is required (CI uses 3.10 and the Docker image uses 3.12).

## Commands

```bash
pip install -r requirements-dev.txt      # runtime deps (requirements.txt) + coverage/flake8/pylint
cp .env.example .env                     # then fill in SERVER_URL, DISCORD_TOKEN, CRAFTY_TOKEN

python -m core                           # run the bot (python core/main.py also works; Docker uses -m core)

python -m unittest                       # all tests (run from repo root)
python -m unittest tests.test_servers_cog                                   # one module
python -m unittest tests.test_servers_cog.TestServerCommands.test_start     # one test
coverage run -m unittest && coverage report

flake8 core tests                        # config in .flake8 (max line length 120)
lizard core                              # complexity per function; Codacy sums it per file (max 20)
pylint core                              # config in pyproject.toml
```

CI (`.github/workflows/pylint-tests.yml`) runs flake8 and pylint with `--exit-zero`, so only test failures fail the build. The code is currently clean under both linters, so keep it that way. Coverage is uploaded to Codacy. Its `tests` job only runs when code changed (a `changes` job with `dorny/paths-filter`); a skipped job still satisfies the required `tests` check on `master`. Add new code or config paths to that filter. Docker images (`twoplay/craftybot`) are built on pushes to `master` (`latest`) and `develop` (`beta`) only when `core/`, `requirements.txt`, `Dockerfile` or `.dockerignore` changed, and always for version tags: `1.2.3` publishes `latest` + `1.2.3` and creates a release, `1.2.3-beta` publishes `beta` + `1.2.3-beta` and a pre-release.

`master` is protected: changes only go in through a pull request whose `tests` check passed and that is up to date with `master`; force pushes and deletion are blocked.

Branching: work on feature branches created from `develop`, then merge them back into `develop`. `master` is the release branch.

Codacy goals (`.codacy.yml` excludes `tests/`): every file must stay at a **total cyclomatic complexity of 20 or less** (Codacy sums Lizard's per-function values; a file above 20 counts as complex, and at most 10% of the files may be). Check with `lizard core` before committing and split a module when it grows past that. Codacy also runs pydocstyle with both D212 and D213 enabled, which contradict each other for multi-line docstrings, so **docstrings in `core` are one line** and longer explanations go into comments. Every public function, method, class and `__init__` needs one. The CSS follows `stylelint-config-standard` plus `color-no-hex` (colors as `rgb()`). Semgrep reports log messages that contain "token" or "password", so pass such variable names as log arguments.

## Architecture

All code lives in the `core` package.

- **`main.py`**: the entry point. `main()` loads `.env`, builds `Settings`, and creates `CraftyClient` and `CraftyBot`. It exits with code 1 if the config is invalid or the log file can't be opened.
- **`log.py`**: `setup_logging(level, log_file)` configures the root logger (stderr plus an optional rotating `LOG_FILE`, plus `LOG_BUFFER` from `log_buffer.py`, an in-memory ring buffer of the last 1000 records that the dashboard reads via `GET /api/logs?after=<id>`). `set_log_level` changes the level at runtime (not persisted). `LOG_LEVEL` applies to the `core` loggers only, while the root (discord.py, urllib3...) never goes below INFO. `bot.run(..., log_handler=None)` lets discord.py log through the root logger. Modules use `logging.getLogger(__name__)`. Command invocations are logged at DEBUG in `CraftyBot.on_command`, and log messages about commands include the user and their ID (`describe_context`).
- **`config.py`**: `Settings.from_env()` is the only place that reads environment variables (with the typed readers in `env.py`, which also holds `ConfigError` and `BASE_DIR`). Relative `FLAGS_FILE`/`LOG_FILE` paths are resolved against the project directory (`BASE_DIR`), not the working directory. It raises `ConfigError` instead of exiting. Secrets are excluded from `repr`. Pass a dict to `from_env` in tests.
- **`crafty/`**: the Crafty client package; import from `core.crafty`, which re-exports everything. `http.py` (`CraftyHttp`) is the only HTTP layer. It uses a `requests.Session`, and every request runs with `asyncio.to_thread` so it doesn't block the event loop. **Any failure raises `CraftyAPIError`**: network errors, non-2xx responses, invalid JSON, or a body whose `status` isn't `"ok"`. `client.py` (`CraftyClient`, `ServerAction`) has the endpoints and returns the unwrapped `data` field. Exception: the backup endpoints answer without the `{"status", "data"}` envelope, so `list_backups` calls `_call(..., envelope=False)`. A missing or mistyped `data` field raises `CraftyAPIError` as well. `list_servers`/`list_backups` leave out entries without an ID, so callers can rely on `server['server_id']`. `stats.py`: `parse_server_id` validates server UUIDs and returns them in canonical form. Always read stats through `player_count` (returns `None` when Crafty's ping failed, because Crafty then reports `online: 0`), `player_names` (`players` is a stringified list), `server_version` and `busy_state` (`waiting_start`/`updating`/`importing`), never the raw fields. `mem` is in bytes. The API was last checked against Crafty 4.11.0.
- **`cache.py`**: `TimedCache(ttl)`, an async cache with a lock (`get(key, load)`, `clear()`), used by the autocomplete and the dashboard status.
- **`bot.py`**: `CraftyBot(commands.Bot)`. Its `setup_hook` logs in with username and password when no token is set, adds the cogs, and copies global app commands to `GUILD_ID` when one is set. `on_command_error` is the **single error handler**: it unwraps `CommandInvokeError`/`HybridCommandError` and looks up the `ErrorRule` in `errors.py` (`ERROR_RULES`: log level, %-style log template, reply; the first matching type wins, so subclasses come first). Commands should simply let `CraftyAPIError` propagate. `COMMAND_PREFIX` lives in `errors.py`.
- **`cogs/base.py`**: `CraftyCog`, the base of the Crafty command cogs (feature flag `cog_check`, `cog_before_invoke` defers the interaction because Crafty calls can exceed Discord's 3-second limit, `server_autocomplete`), and the `ServerId` converter that validates IDs. Commands reference the inherited autocomplete as `CraftyCog.server_autocomplete`. **`cogs/autocomplete.py`**: `Autocomplete` suggests servers (cached 60 seconds) and backups (30 seconds, owner only); the bot shares one instance between the cogs. **`cogs/servers.py`**: `list`, `stats`, `start`, `stop`, `restart`. **`cogs/backups.py`**: the owner-only `backup` and `select_backup`. All are `hybrid_command`s, so each works with the `>` prefix and as a slash command.
- **`cogs/admin.py`**: owner-only commands `sync`, `clear`, `commands` and `get_token`. Slash commands only appear in Discord after an owner runs `>sync`.
- **`cogs/auto_stop.py`**: a `tasks.loop` that is always loaded and runs every `AUTO_STOP_SLEEP_TIME` seconds while the `auto_stop` feature flag is on (`ENABLE_AUTO_STOP_SERVER` only sets the flag's default). A running server is stopped once it had 0 players at two checks in a row, so a freshly started server gets a full interval. Servers with an unknown player count or a busy state are skipped. Errors are logged, and the loop keeps running.
- **`web/`**: the dashboard (only loaded when `WEB_ENABLED=true`). `dashboard.py` is the `WebDashboard` cog: it builds the aiohttp app and runs the server in `cog_load`. If the server can't bind (port in use, no permission, wrong `WEB_HOST`), `cog_load` cleans up and raises `DashboardStartError`, which `setup_hook` logs so the bot keeps running without the dashboard. `api.py` (`StatusApi`): `/healthz`, `/api/status` (built by `status.py` from `summary.py`, cached for 15 seconds) and `GET/PUT /api/flags`. `logs_api.py` (`LogApi`): `GET /api/logs?after=<id>` and `PUT /api/log-level`. `static.py` serves the files listed in `STATIC_FILES` (cached after the first read), so **add new files in `web/static/` there**. `security.py` holds the middleware: basic auth with `WEB_PASSWORD`, or without a password a Host check against DNS rebinding (IP addresses, `localhost` and `WEB_ALLOWED_HOSTS` only), plus a strict CSP and the security headers on every response including 404/405. The page therefore must not use inline scripts or styles. `changes.py` (`read_change`) checks the write requests: they need `WEB_PASSWORD` to be set and the `X-Crafty-Bot: 1` header (CSRF protection). The page is plain ES modules (`app.js` wires `api.js`, `status.js`, `servers.js`, `flags.js`, `logs.js`, `log-view.js`). `api.js` builds request URLs from `location.origin`, because `fetch` rejects relative URLs on pages opened as `http://user:pw@host/`. Test it with `aiohttp.test_utils.TestClient` on `dashboard.app`.
- **`flags.py`**: `FeatureFlags` holds runtime switches (`auto_stop` and `command_<name>` for each server command). Only values that differ from the default are saved to `FLAGS_FILE` (atomic write, in `flag_store.py`). A broken file is logged and ignored. `bot.flags` is the single instance. `CraftyCog.cog_check` raises `FeatureDisabled` for disabled commands, and `AutoStop` is always loaded and checks the `auto_stop` flag on every run. Add a new command to `COMMAND_FLAGS` to make it switchable.
- **`formatting.py`**: turns Crafty data into Discord code-block text (single values such as memory and players are formatted in `values.py`). Send long output through `split_message`, which keeps each message under Discord's 2000-character limit without splitting a code block. **`help_command.py`**: the `>help` output.

## Tests

The tests use `unittest`, with `IsolatedAsyncioTestCase` for async code. Cog commands are tested by calling `cog.<command>.callback(cog, ctx, ...)` with a `MagicMock` ctx whose `reply` is an `AsyncMock`, and a mocked `CraftyClient`. `CraftyClient` itself is tested by injecting a mocked `session`. Use `assertLogs` for code paths that log warnings so the test output stays clean.

`core/main.py` loads the real `.env` from the repo root. To try the startup path without connecting to Discord, force a config error (e.g. `AUTO_STOP_SLEEP_TIME=0 python -m core`).
