# MS021 functional test suite (TeaStore)

- System ID: MS021
- Repository: https://github.com/DescartesResearch/TeaStore
- Commit: 34b37f7e7be433ce72d5f9455e66922a13116749
- Services in scope: webui, auth, persistence, image, recommender. The registry runs as infrastructure; the database is MariaDB. Kieker monitoring and RabbitMQ are not run.

## Public contract

The web UI is the only port the original publishes, so the suite tests it and not the internal REST APIs. All paths are under `/tools.descartes.teastore.webui`.

| Method | Path | Behaviour |
| --- | --- | --- |
| GET | / | home with the five categories |
| GET | /category?category={id}&page={n} | product list, 20 per page by default |
| POST | /category (number, page, category) | set products per page, redirect |
| GET | /product?id={id} | product with three recommendations |
| GET | /login | login form |
| POST | /loginAction | log in (username, password, referer) or log out (logout) |
| GET | /cart | cart |
| POST | /cartAction | add, remove, update, proceed to checkout, confirm order |
| GET | /order | order form; redirects home when the cart is empty |
| GET | /profile | user data and orders; redirects home when signed out |
| GET | /about, /status, /database | information pages |
| GET | /rest/ready/isready | `true` |

Unknown paths redirect to the home page. Unknown records give 404 and unparsable numbers give 500, both as HTML error pages.

## Start the system

Run from Git Bash with Docker running. The project targets Java 11. No source file is changed except line endings of `start.sh` on Windows.

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS021/src"
git clone <repository or local copy> "$SRC"
git -C "$SRC" checkout 34b37f7e7be433ce72d5f9455e66922a13116749
cd "$SRC"
sed -i 's/\r$//' utilities/tools.descartes.teastore.dockerbase/start.sh
MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC"):/src" -v ms021_m2:/root/.m2 -w /src \
  maven:3.9.9-eclipse-temurin-11 mvn -B -q -DskipTests package
# The service Dockerfiles start FROM this name; build it locally instead of pulling it.
docker build -t descartesresearch/teastore-base:latest utilities/tools.descartes.teastore.dockerbase
for s in registry persistence auth image recommender webui; do
  docker build --pull=false -t ms021-$s services/tools.descartes.teastore.$s
done

export MS021_SRC="$(cygpath -m "$SRC")"
cd "$ROOT/test_suites/MS021"
docker compose -f docker-compose.ms021.yml up -d
```

The web UI listens on 127.0.0.1:21080. The suite waits until the database is populated and the recommender is trained.

## Run the tests

```bash
python -m venv "$ROOT/microservices/local/MS021/venv"
PY="$ROOT/microservices/local/MS021/venv/Scripts/python"
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://127.0.0.1:21080` | server root; the web application path is appended |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `REVERSE_ORDER` | unset | `1` runs the tests in reverse order |

## State and reset

Carts and sessions live in cookies; only placed orders are stored. Order tests compare before and after, so reruns need no reset. Reset by recreating the stack:

```bash
docker compose -f docker-compose.ms021.yml down
docker compose -f docker-compose.ms021.yml up -d
```

## Limits

- Assertions read the HTML, so a monolith must keep the element structure the tests parse.
- Images, the choice of recommended products and the session cookie format are not asserted.
- The database regeneration action is not exercised.

## Quirk tests

Tests marked `quirk` assert current behaviour that looks like a defect:

1. A page number past the end shows the first page.
2. Unparsable numeric parameters give 500.
3. Zero or negative quantities are silently ignored; a non-numeric quantity gives 500.
4. A badly formatted expiry date gives 500.
5. Confirming an order while signed out gives 404.
6. Posting `/loginAction` without fields redirects home.

## Pinned source

The source is registered as a submodule: `git submodule update --init datasets/microservices/MS021`. The start steps above work from that revision; build from a disposable copy under the ignored `datasets/microservices/local/MS021/src`.
