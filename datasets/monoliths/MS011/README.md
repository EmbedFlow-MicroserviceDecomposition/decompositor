# MS011 monolith

Single Spring Boot app (Java 17+, Maven) on 127.0.0.1:25080.

Build: `mvn -q -DskipTests package`
Start: `java -jar target/monolith.jar`

Endpoints (same paths as the gateway): `GET /city/info?name=<city>`, `GET /route/route`.
