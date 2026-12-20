# MS034 monolith

api-gateway, service-one and service-two of microservices-sample as one application.
Requires Docker with Compose; nothing else.

Build and start (http://127.0.0.1:26090):

    docker compose -p ms034m up -d --build

Fresh reset (all state is in memory, so recreating the container is enough):

    docker compose -p ms034m up -d --force-recreate

Stop:

    docker compose -p ms034m down

## Behaviour

- `GET /` gateway greeting; `/actuator`, `/actuator/health`, `/actuator/info`.
- `GET /service-one` value is renewed every 60 s.
- `GET /service-two` value is generated once per start, as in the original.
- Each service lists the other's current value under `remainingNameValuePair`.
- `/service-three/**` fails with 500, as the configured but missing route did.
- `/service-two/swagger-ui.html`, `/service-two/v3/api-docs[.yaml]`.
