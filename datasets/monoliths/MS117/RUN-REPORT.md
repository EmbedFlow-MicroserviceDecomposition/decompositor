# MS117 monolith: final acceptance runs

Application: `monolith/` started with `docker compose up -d --build --wait` (image rebuilt from source with
`--no-cache`, fresh volumes), base URL `http://127.0.0.1:20127`.

## Run 1: right after a fresh start with freshly seeded data

```
run MS117-20261223T185709Z
system MS117: 201 passed, 0 failed, 7 skipped
T24ad6af5  skipped
T2898b5d5  skipped
Ta013d76e  skipped
Tb7ff0ba5  skipped
Te1978d3e  skipped
Ted15db95  skipped
Tf4532068  skipped
```

## Run 2: same running instance, no restart

```
run MS117-20261223T185812Z
system MS117: 201 passed, 0 failed, 7 skipped
T24ad6af5  skipped
T2898b5d5  skipped
Ta013d76e  skipped
Tb7ff0ba5  skipped
Te1978d3e  skipped
Ted15db95  skipped
Tf4532068  skipped
```
