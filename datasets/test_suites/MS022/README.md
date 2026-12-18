# MS022 (mall-swarm) black-box functional suite

- System ID: MS022
- Repository: https://github.com/macrozheng/mall-swarm
- Commit: 04c442fe318356bae4445a109dde7af297ce1e84
- Services run: mall-gateway, mall-admin, mall-portal, mall-search, mall-auth, mall-demo (mall-monitor is not started)

## Startup

Needs Docker (about 8 GB for the VM), Python 3.11 and Git Bash. All host ports are in 22000-22005, bound to 127.0.0.1. Compose project: `ms022`.

```bash
SUITE="D:/Final Year Project/decompositor/datasets/test_suites/MS022"
WORK="D:/Final Year Project/decompositor/datasets/microservices/local/MS022"

git clone -c core.autocrlf=false https://github.com/macrozheng/mall-swarm "$WORK/src"
git -C "$WORK/src" checkout 04c442fe318356bae4445a109dde7af297ce1e84

# build the jars (no source changes are needed, so there is no build-fixes.patch)
MSYS_NO_PATHCONV=1 docker run --rm --memory 2500m -v "$(cygpath -m "$WORK/src"):/src" -v ms022_m2:/root/.m2 \
  -w /src maven:3.9-eclipse-temurin-17 mvn -B -q package -DskipTests -Ddocker.skip=true

export MS022_SRC="$(cygpath -m "$WORK/src")"
cd "$SUITE"
docker compose -f docker-compose.ms022.yml up -d --build --wait db redis mongo rabbit es minio nacos-registry
docker compose -f docker-compose.ms022.yml up -d        # publishes the Nacos configs, then starts the apps
```

The suite waits up to `READY_TIMEOUT` seconds for the applications, so it can be started straight away.

## Running

```bash
python -m venv "$WORK/venv"
"$WORK/venv/Scripts/python" -m pip install -r requirements.txt
"$WORK/venv/Scripts/python" -m pytest          # about 100 s
"$WORK/venv/Scripts/python" -m pytest -m "not quirk"
"$WORK/venv/Scripts/python" -m pytest -m "not slow"
```

| Variable | Default | Meaning |
|---|---|---|
| BASE_URL | http://127.0.0.1:22000 | Gateway (or monolith) root |
| ADMIN_BASE_URL, PORTAL_BASE_URL, SEARCH_BASE_URL, AUTH_BASE_URL, DEMO_BASE_URL | BASE_URL/mall-admin, /mall-portal, /mall-search, /mall-auth, /mall-demo | Per-service roots |
| ADMIN_USERNAME, ADMIN_PASSWORD | admin, macro123 | Seeded super administrator |
| POINTS_MEMBER_USERNAME, POINTS_MEMBER_PASSWORD | test, 123456 | Seeded member with a points balance |
| READY_TIMEOUT | 300 | Seconds to wait for the system |
| ASYNC_TIMEOUT | 150 | Seconds to wait for the delayed order cancellation |

Direct service ports (22001 admin, 22002 portal, 22003 search, 22004 auth, 22005 demo) skip the gateway, which is the only place authentication for admin and the permission checks happen. The suite is meant to run through the gateway. No test needs per-service URLs, so none is marked `split_view`.

Markers: `quirk` asserts current behaviour that looks like a bug or a framework artifact; `slow` waits about a minute for the order-timeout queue.

## State and reset

Tests create their own randomly named data and can run in any order and repeatedly on a dirty database. Exceptions to know about:

- The suite sets the normal-order timeout to 1 minute while it runs and restores it afterwards. An interrupted run leaves it at 1; the next complete run restores 120. The RabbitMQ delay queue only expires its head, so messages left by other traffic with a longer timeout would delay the `slow` test.
- `test_points.py` spends 100 of the seeded member's 3900 points per run (about 39 runs), then skips.
- Data accumulates in MySQL, MongoDB, Elasticsearch and MinIO.
- Run one suite at a time against a system; the order timeout and the order sweep are global.

Full reset:

```bash
docker compose -f docker-compose.ms022.yml down -v
```

then repeat the two `up` commands. `docker volume rm ms022_m2` removes the Maven cache.

## Deviations from the repository's deployment

No source file is changed.

- Elasticsearch 8.18.8 with the IK plugin (`es/Dockerfile`) instead of 7.17.3: the application's Java client is 8.x and cannot talk to a 7.x server.
- MinIO comes from `cgr.dev/chainguard/minio` (pinned by digest), because `minio/minio` could no longer be pulled from Docker Hub or Quay.
- The repository's `config/*/*-prod.yaml` files are published unchanged to Nacos 2.1.0 under the namespace `public`, which is the one the 3.x Nacos client reads.
- `mysql-users.sql` creates the `reader` account those configs use.
- mall-admin gets `MINIO_ENDPOINT=http://minio:9000`.
- Logstash, Kibana, nginx and mall-monitor are not started (the apps log connection warnings for Logstash).
- Jars run on `maven:3.9-eclipse-temurin-17` with 256 MB heaps instead of per-service images. Elasticsearch has a 384 MB heap.
- No Alipay or Aliyun OSS credentials exist: only signature generation, callbacks and failure behaviour are observable.

## Suspected bugs (asserted by `quirk` tests)

Authorization and data exposure:
- Anyone can register an admin account, and the response (like `/sso/info`) contains the password hash. Such an account, with no role, can use admin endpoints that have no resource entry, for example the OSS policy.
- `/minio/upload` needs no login.
- Any member can read any order and mark any order paid (`/order/detail/{id}`, `/order/paySuccess`).
- The registration SMS code is returned in the HTTP response.
- Resetting a forgotten password requires being logged in.
- The cart keeps whatever price the client sends.

Stock, orders and promotions:
- Paying a cancelled order revives it and drives locked stock negative.
- Admin "close order" does not release locked stock.
- A refused delivery still writes a "shipped" history entry.
- Return requests are not checked against any order.
- `/product/create` drops the SKU promotion price, so pricing a cart with a single-item promotion product is a server error until the product is saved again.
- `/sku/update/{pid}` erases the promotion price and the stock lock.
- A member who never had points gets a server error when trying to use points; points spent are not returned on cancel.

Other:
- `/product/search` without `pageNum` returns an empty page with a non-zero total.
- Portal search shows unpublished products.
- `/alipay/notify` answers a rejected notification with HTTP 404.
- Server errors for: a missing product's detail, an address update without `defaultStatus`, page 0 of a MongoDB list, `pageSize=0` in search.
- Clearing a never-used cart reports failure; deleting an unknown read-history id reports success.
- The demo service requires the brand flags it documents as optional.

## Coverage

245 of 245 endpoints are requested by the suite (mall-admin 160, mall-auth 1, mall-demo 11, mall-portal 65, mall-search 8). An endpoint is one HTTP method and path declared by a `@RestController`/`@Controller` mapping in the source; class-level mappings are not endpoints of their own, and actuator and API-doc paths are not counted. The count was taken from the requests recorded during a run.

241 of them return a successful result at least once. The others are only exercised on their failure path:

- mall-portal GET /alipay/pay
- mall-portal GET /alipay/webPay
- mall-portal POST /alipay/notify
- mall-portal GET /alipay/query

Untested endpoints:

None.

Requests reaching an endpoint do not mean every parameter or branch of it is checked. Not covered: real Alipay and OSS transactions, and MinIO object download.
