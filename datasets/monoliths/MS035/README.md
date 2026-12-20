# micro-company monolith (MS035)

One Spring Boot 1.5 / Java 8 application replacing the API gateway, the token server and the blog and project
command and query services.

## Build and start

Needs Docker only. The first build downloads the Maven dependencies.

    docker compose up -d --build

Everything is served on http://127.0.0.1:25090:

| Path | Former service |
| --- | --- |
| `/command/blog/...` | command-side-blog |
| `/query/blog/...` | query-side-blog |
| `/command/project/...` | command-side-project |
| `/query/project/...` | query-side-project |
| `/uaa/...` | authserver |
| `/`, `/info`, `/health`, `/routes`, `/socket/`, `/company` | api-gateway |

Startup takes about 15 seconds. Without Docker: `mvn package` with JDK 8, then `java -jar target/monolith.jar`
(listens on port 9000).

## Fresh reset

All state (event store, read model, sessions, issued codes) is in memory:

    docker compose up -d --force-recreate

## Example

    curl -X POST http://127.0.0.1:25090/command/blog/blogpostcommands -H 'Content-Type: application/json' \
      -d '{"title":"t","rawContent":"c","publicSlug":"s","draft":true,"broadcast":false,"publishAt":"2030-01-01T00:00:00.000+0000","category":"ENGINEERING"}'
    curl http://127.0.0.1:25090/query/blog/blogposts
    curl -u acme:acmesecret http://127.0.0.1:25090/uaa/oauth/token -d grant_type=password -d username=idugalic -d password=idugalic

## Behaviour kept on purpose

- The gateway refuses every bearer token with 401 `invalid_token`, including genuine tokens from `/uaa`.
  Without a token all commands are accepted and recorded as `anonymousUser`.
- Updating a project does not change the query side.
