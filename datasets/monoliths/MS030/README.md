# MS030 monolith
Build: `mvn -q -DskipTests package`
Start: `java -jar target/ms030-monolith.jar` (listens on 127.0.0.1:23080)
Endpoints (gateway-compatible): `/api/accounts/**`, `/api/customers/**`.
