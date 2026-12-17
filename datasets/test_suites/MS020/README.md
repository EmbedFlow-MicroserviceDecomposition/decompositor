# MS020 functional test suite (piggymetrics)

- System ID: MS020
- Repository: https://github.com/sqshq/piggymetrics
- Commit: 6bb2cf9ddbca980b664d3edbb6ff775d75369278
- Images: `sqshq/piggymetrics-*:fd5ee3c` (built 2021-01-19 from fd5ee3c; only `README.md` differs from 6bb2cf9). amd64 only, run under emulation on Apple Silicon.
- Services in scope: auth-service, account-service, statistics-service, notification-service. Config, registry, gateway and RabbitMQ run as infrastructure. Monitoring and turbine (Hystrix dashboards) are not run.

## Public contract

A monolith tested with a single `BASE_URL` must serve these paths. Errors from Spring's default handlers are not compared, only status codes.

| Method | Path | Behaviour |
| --- | --- | --- |
| POST | /uaa/oauth/token | OAuth2 token. Client `browser` with empty secret (HTTP Basic). Grants `password` (scope `ui`, the default) and `refresh_token` |
| GET | /uaa/users/current | Bearer; the authenticated principal (`name`, `authenticated`) |
| POST | /accounts/ | Public sign-up `{username 3-20, password 6-40}`; returns the new account; 400 if taken or invalid |
| GET | /accounts/demo | Public demo account (seeded) |
| GET | /accounts/{name} | 403 for other names with a user token |
| GET, PUT | /accounts/current | Bearer; read or replace incomes, expenses, saving and note. PUT records a statistics data point |
| GET | /statistics/current | Bearer; data points of the user, one per day, amounts normalised to USD per day |
| GET | /statistics/demo | Bearer; demo data points (none) |
| GET | /statistics/{name} | 403 for other names with a user token |
| GET, PUT | /notifications/recipients/current | Bearer; read or replace email and REMIND/BACKUP schedules |
| GET | / | Browser UI (HTML) |

Users cannot create login users or write statistics directly: `POST /uaa/users` and `PUT /statistics/{name}` must not succeed with a user token (403, 404 or 405).

## Start the system

Docker must run with emulation for amd64.

```bash
cd ~/Desktop/FYP/private-suites/MS020/startup
docker compose up -d
```

The gateway is published on `127.0.0.1:20400`. Startup takes 2-4 minutes under emulation; the suite waits (`READY_TIMEOUT`).

Deviations from the repository's `docker-compose.yml`:

- Pinned image tags instead of `latest`. Fixed service passwords in `ms020.env`.
- No monitoring or turbine-stream-service containers. Only the gateway is published.
- **Exchange rates come from a local stub** (`rates-stub.conf`, nginx) through `spring.cloud.config.server.overrides`. The external API now needs a key and returns 401, which made every statistics write fail. The stub serves fixed rates against USD: EUR 0.8, RUB 80. The monolith's scoring environment must provide the same stub to the monolith.

## Run the tests

```bash
cd ~/Desktop/FYP/private-suites
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r MS020/suite/requirements.txt
cd MS020/suite && ../../.venv/bin/python -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://127.0.0.1:20400` | application root |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `SETTLE_TIMEOUT` | `20` | seconds to wait for statistics after an account save |
| `REVERSE` | unset | `1` runs the tests in reverse order |

Run serially. For an implementer, use `../run_suite.sh MS020 <BASE_URL>`, which prints sanitized results only.

## State and reset

Every test signs up its own users with unique names, so the suite can run on a dirty system and in any order. It needs only the seeded demo account. The readiness check signs up one user and saves an account.

Reset the original system with `docker compose down -v && docker compose up -d` (the MongoDB data lives in anonymous volumes). The runner does not reset a monolith; the suite does not depend on it.

## Waiting for derived data

An account save updates statistics synchronously in the original system, but through a Hystrix-protected call that can fall back on a slow start. Statistics checks poll for up to `SETTLE_TIMEOUT` seconds. Tests that expect no change wait the full period.

## Quirk tests

Tests marked `quirk` assert behaviour that looks like a bug or a framework artifact. A monolith must reproduce them to pass; to score without them use `-m "not quirk"`.

## Suspected bugs and oddities

1. A notification save without `scheduledNotifications` returns 500 and stores nothing (asserted, quirk).
2. Account accepts null `incomes`/`expenses`, but statistics requires them, so no data point is recorded and any earlier one stays (asserted, quirk).
3. Logging in again returns the same access and refresh token while the old one is valid (asserted, quirk). A refresh revokes the old access token (asserted).
4. `/uaa/users/current` returns the whole Spring principal, including the password hash. Only `name` and `authenticated` are asserted.
5. Statistics rounding: currency ratios are rounded to 4 places before multiplying, and period ratios are binary doubles (asserted through exact expected values).
6. `GET /accounts/{own name}` is 403 for the owner as well (asserted).
7. The exchange-rates API is cached per day in memory, so rates change only after midnight or a restart (not tested; the stub rates are fixed).

## Not covered

- Scheduled e-mail reminders and backups (daily cron jobs; SMTP uses dummy credentials and always fails). Not observable through the API within a test run.
- Actuator, Eureka, config server, Hystrix and RabbitMQ: infrastructure.
- `POST /accounts` without the trailing slash (redirect artifact), HEAD and OPTIONS.
- Error response bodies, concurrency and load, behaviour while a service is down.
- Static UI assets other than the index page.

## Baseline

`baseline-report.txt`: 135 tests, all passing after reset, on a dirty system, in reverse order, after a second reset, and through `run_suite.sh`.
