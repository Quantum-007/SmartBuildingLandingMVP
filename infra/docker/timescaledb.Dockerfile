FROM timescale/timescaledb:2.17.2-pg16

# Bake schema migrations into the image so first boot creates hypertables,
# continuous aggregates, retention policies, dispatch audit, and alert history.
COPY infra/migrations/ /docker-entrypoint-initdb.d/
