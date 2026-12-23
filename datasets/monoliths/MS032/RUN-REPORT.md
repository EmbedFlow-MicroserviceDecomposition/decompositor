# MS032 monolith: acceptance suite runs

Monolith image built with `docker compose build`, then started with `docker compose down -v && docker compose up -d` in `monolith/`
(fresh databases), base URL `http://127.0.0.1:20330`.

## Run 1: right after a fresh start with freshly seeded data

```
$ ./run-suite.sh http://127.0.0.1:20330
run MS032-20261219T134414Z
system MS032: 78 passed, 0 failed, 0 skipped
```

## Run 2: again, without restarting the monolith

```
$ ./run-suite.sh http://127.0.0.1:20330
run MS032-20261219T134612Z
system MS032: 78 passed, 0 failed, 0 skipped
```
