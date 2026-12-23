# MS020 run report

Monolith started with `cd monolith && docker compose down -v && docker compose up -d`
(empty MongoDB plus the demo seed), listening on `http://127.0.0.1:20420`.

## Run 1: right after the fresh start

```
$ ./run-suite.sh http://127.0.0.1:20420
run MS020-20261223T170248Z
system MS020: 135 passed, 0 failed, 0 skipped
```

## Run 2: same instance, no restart

```
$ ./run-suite.sh http://127.0.0.1:20420
run MS020-20261223T170352Z
system MS020: 135 passed, 0 failed, 0 skipped
```
