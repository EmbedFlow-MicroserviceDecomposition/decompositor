# MS020 PiggyMetrics monolith: build and start

One Spring Boot application (`monolith/`) containing auth-service, account-service,
statistics-service and notification-service, with one MongoDB and a stub of the exchange
rates API.

| What | Address |
|---|---|
| Monolith (API + UI) | `http://127.0.0.1:20420` |
| Exchange rates stub (nginx) | `http://127.0.0.1:20421` (in compose: `http://rates-stub`) |
| MongoDB 4.4 | `127.0.0.1:20422` (in compose: `mongodb:27017`), database `piggymetrics` |

Paths are the same as behind the original gateway: `/uaa/...`, `/accounts/...`,
`/statistics/...`, `/notifications/...` and the UI at `/`.

## Start with Docker Compose (recommended)

```bash
cd monolith
docker compose up -d --build
```

This starts:

- `mongodb` (mongo:4.4)
- `mongo-seed`, a one-shot container that runs the original `account-service-dump.js`
  (demo account) on every start, like the original account-mongodb image
- `rates-stub` (nginx:1.27-alpine serving `rates-stub.conf`)
- `app`, the monolith built from `Dockerfile` (Maven + JDK 17 build, JRE 17 runtime)

The application is ready when `curl http://127.0.0.1:20420/accounts/demo` returns the demo account
(about 10 seconds after the containers start).

Stop: `docker compose down`. Reset all data: `docker compose down -v`, then `up -d` again
(you get an empty database plus the demo seed).

## Build and run without Docker for the application

Requirements: JDK 17+, Maven 3.6+.

```bash
cd monolith
mvn -DskipTests package                      # -> target/piggymetrics-monolith.jar
docker compose up -d mongodb mongo-seed rates-stub
MONGODB_URI=mongodb://127.0.0.1:20422/piggymetrics \
RATES_URL=http://127.0.0.1:20421 \
java -Duser.timezone=UTC -XX:-ShowCodeDetailsInExceptionMessages \
     -jar target/piggymetrics-monolith.jar
```

`-Duser.timezone=UTC` keeps statistics data points at UTC midnight as in the original
containers. `-XX:-ShowCodeDetailsInExceptionMessages` keeps Java 8 style
NullPointerException messages, which appear in some error responses.

## Configuration

Set as environment variables (or `--name=value` arguments). Defaults are in
`monolith/src/main/resources/application.yml`.

| Variable | Default | Meaning |
|---|---|---|
| `SERVER_PORT` | `20420` | HTTP port |
| `MONGODB_URI` | `mongodb://127.0.0.1:27017/piggymetrics` | MongoDB connection; all four services share this database (collections `users`, `accounts`, `datapoints`, `recipients`) |
| `RATES_URL` (property `rates.url`) | `http://127.0.0.1:20421` | base URL of the exchange rates API; the app calls `GET <rates.url>/latest?base=USD` |
| `ACCOUNT_SERVICE_PASSWORD` | `ms020-account` | secret of OAuth2 client `account-service` (scope `server`) |
| `STATISTICS_SERVICE_PASSWORD` | `ms020-statistics` | secret of OAuth2 client `statistics-service` (scope `server`) |
| `NOTIFICATION_SERVICE_PASSWORD` | `ms020-notification` | secret of OAuth2 client `notification-service` (scope `server`) |
| `remind.cron`, `backup.cron` | `0 0 0 * * *`, `0 0 12 * * *` | scheduled e-mail jobs (same as the original; SMTP settings under `spring.mail`) |

The client secrets match `env/original/ms020.env`. The OAuth2 client `browser` (password grant,
scope `ui`, empty secret) is unchanged. Access tokens are kept in memory, as in the original
auth service, so they become invalid when the application restarts.

To point at a different rates stub, set e.g. `RATES_URL=http://my-stub:8080` in the `app`
service of `monolith/docker-compose.yml`.

## Acceptance suite

```bash
./run-suite.sh http://127.0.0.1:20420
```
