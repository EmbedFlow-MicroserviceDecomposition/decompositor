# MS033 monolith (todo / reminder application)

One Spring Boot 1.5 / Java 8 application replacing api-gateway, oauth-server, user-service and
remainder-service. It serves the gateway paths and `/oauth/token` on http://127.0.0.1:23090.

## Build and start

Only Docker is needed; Maven runs inside the build stage.

    docker compose -p ms033m up -d --build

Without Docker (JDK 8): `mvn package && java -jar target/app.jar --server.port=23090`.

## Fresh reset

All data is in an in-memory H2 database, so recreating the container restores the seed data:

    docker compose -p ms033m up -d --force-recreate

Stop with `docker compose -p ms033m down`.

## Use

    curl -u todo-app:123456 -d grant_type=password -d username=apssouza22@gmail.com -d password=1234 \
         http://127.0.0.1:23090/oauth/token

Then send `Authorization: Bearer <access_token>` to `GET /todos`, `GET /accounts`,
`GET /accounts/me`, `GET|POST /accounts/me/todos`.
