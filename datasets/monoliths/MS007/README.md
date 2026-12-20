# CoolStore monolith (MS007)

One Spring Boot application replacing `coolstore-gw`, `catalog-service`,
`inventory-service`, `cart-service`, `rating-service` and `review-service`.
The API is at `http://127.0.0.1:22090/api/`.

Java 8, Spring Boot 1.4.1, Camel 2.18.1 and Hystrix, as in the original gateway.
All data is held in memory; there are no database containers.

## Build and start

    docker compose up -d --build

The image builds the jar with Maven, so only Docker is needed. It is ready when
`docker compose logs` shows `Started ApiGatewayApplication`.

## Fresh reset

    docker compose restart

Carts and ratings are discarded. Ratings start empty, as observed on the running original.

## Stop

    docker compose down

## Layout (under src/main/java/com/redhat/coolstore)

| Package | Content |
|---|---|
| `api_gateway` | the original gateway routes, fallbacks and models |
| `cart`, `catalog`, `inventory`, `rating`, `review` | the logic and data of each service |
| `inprocess` | what replaces the HTTP calls between services |

`class-mapping.json` maps every class to its original service.

`inprocess.Backends` reproduces what a client could observe of each HTTP hop:
URI encoding and decoding, path matching, `Accept` negotiation, status codes and
the `X-Application-Context: cart-service` response header. A failed call still
reaches the Hystrix fallback of the gateway route.

## Differences from the original

- No SSO, pricing (Drools) service or web UI. Static files and the management port are not served.
- A backend can no longer be down, slow or restarted on its own.
- Calls are faster, so timing-dependent Hystrix behaviour (when a circuit opens
  or closes under a burst of failures) can differ.
- Rating updates are atomic; the original could lose one under concurrent writes.
