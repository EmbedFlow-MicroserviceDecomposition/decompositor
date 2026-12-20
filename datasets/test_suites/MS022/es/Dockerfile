# mall-search's Java client (Elasticsearch 8.x) cannot talk to the 7.17.3 server of
# document/docker/docker-compose-env.yml, so the 8.x line is used, with the IK analyzer
# that EsProduct's mappings require.
FROM elasticsearch:8.18.8
RUN elasticsearch-plugin install -b https://release.infinilabs.com/analysis-ik/stable/elasticsearch-analysis-ik-8.18.8.zip
