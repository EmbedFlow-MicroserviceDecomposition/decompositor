#!/bin/sh
# Publishes the repository's own Nacos configs (config/*/*-prod.yaml), unchanged.
# The 3.x Nacos client asks for namespace "public", which a 2.1.0 server keeps apart from its default one.
set -e
until curl -sf http://nacos-registry:8848/nacos/v1/console/health/readiness >/dev/null; do sleep 2; done
for f in /config/*/*-prod.yaml; do
  id=$(basename "$f")
  until [ "$(curl -s -X POST http://nacos-registry:8848/nacos/v1/cs/configs --data-urlencode "dataId=$id" -d tenant=public -d group=DEFAULT_GROUP -d type=yaml --data-urlencode "content@$f")" = "true" ]; do sleep 2; done
  echo "published $id"
done
