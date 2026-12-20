# MS004 FTGO monolith

Single Spring Boot application (in-memory state, fresh at every start) serving the consumer, restaurant,
order, kitchen, accounting, delivery and order-history services plus the api-gateway routing on one port.
Kafka/CDC/Eventuate sagas are replaced by an in-process FIFO message bus (`MessageBus`) that delivers events
and saga steps asynchronously (default 25 ms per hop, `monolith.bus.delay-ms`).

## Build
    mvn -DskipTests package

## Start (127.0.0.1:26080)
    java -jar target/ftgo-monolith.jar

Base URL: `http://127.0.0.1:26080`

## Endpoints
- POST /consumers, GET /consumers/{id}
- POST /restaurants, GET /restaurants/{id}
- POST /orders, GET /orders/{id} (gateway format `{orderInfo:{orderId,state}}`), POST /orders/{id}/cancel, POST /orders/{id}/revise
- GET /orders?consumerId= (order history)
- POST /tickets/{id}/accept
- GET /accounts/{id}
- POST /couriers/{id}/availability, GET /deliveries/{id}
- GET /actuator/health
- Clash variants: /order-service/orders/{id}, /order-service/restaurants/{id}, /kitchen-service/restaurants/{id}, /order-history/orders/{id}
- POST /kitchen-service/tickets/{id}/accept (alias of /tickets/{id}/accept)

## Running the full suite
Set `BASE_URL` to the base URL above, then `ORDER_BASE_URL`, `KITCHEN_BASE_URL` and `ORDER_HISTORY_BASE_URL`
to that URL plus `/order-service`, `/kitchen-service` and `/order-history`.
