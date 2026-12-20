# MS022 mall-swarm monolith

One Spring Boot app (Java 17+, Maven) on `http://127.0.0.1:27080` serving what the gateway fronted:
`/mall-admin/**`, `/mall-portal/**`, `/mall-search/**`, `/mall-auth/**`, `/mall-demo/**`.
Gateway whitelist, Sa-Token login/permission checks (Redis `auth:pathResourceMap`) and CORS are a servlet filter;
Feign calls (auth, demo) are in-process; Nacos/actuator/swagger/monitor are dropped.

## Infrastructure (docker compose project `ms022m`, ports 27000-27999)
MySQL 5.7 (27306, seeded from `db/mall.sql` = repo's own script, on first start of an empty volume-less container),
Redis (27379), MongoDB 4.4 (27017), RabbitMQ (27672, vhost /mall, mall/mall), Elasticsearch + IK (27200), MinIO (27000, minioadmin).
Elasticsearch image `ms022-elasticsearch:8.18.8` = `elasticsearch:8.18.8` + `elasticsearch-plugin install analysis-ik` 8.18.8
(build it with a 2-line Dockerfile if absent).

    docker compose -p ms022m up -d mysql redis rabbitmq
    docker compose -p ms022m up -d mongo elasticsearch minio

Fresh seed state: `docker compose -p ms022m down` (no named volumes) then `up` again.

## Build and start
    mvn -DskipTests package
    java -Xms128m -Xmx384m -jar target/mall-monolith.jar

Derived from mall-swarm under Apache-2.0; see `LICENSE` and `NOTICE`.

Admin login: admin / macro123; member: test / 123456.
