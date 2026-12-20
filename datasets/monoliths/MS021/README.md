# TeaStore monolith (MS021)

webui, auth, persistence, image, recommender and registry in one Tomcat 10.0.27 / JDK 11
application, with MariaDB 10.4.12. Docker is the only prerequisite; Maven runs in the build.

## Build and start

    docker compose up -d --build

- Shop: http://127.0.0.1:21090/tools.descartes.teastore.webui/
- Database: 127.0.0.1:21306 (teauser / teapassword, schema teadb)

The UI answers at once. Data and images are generated in the background; wait until
`/tools.descartes.teastore.webui/status` shows "OK and populated" (Persistence, Image) and
"OK and trained" (Recommender). `/rest/ready/isready` is true as soon as the web UI is up,
as in the original.

## Fresh reset

    docker compose down -v
    docker compose up -d

A plain `docker compose restart app` keeps the database and skips data generation.

## Notes

- Heap is limited to 512 MB (container 900 MB), the database container to 384 MB.
- The status page shows the original host names (`webui:8080`, ...) for the modules.
- `class-mapping.json` maps each class to its original service; `NOTICE` lists the changes.
