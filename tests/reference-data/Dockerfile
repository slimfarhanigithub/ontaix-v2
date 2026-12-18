# The loader of the reference data: generates the files from the seed into the shared volume, builds
# TPC-H at scale factor 1 when asked (REFDATA_WITH_TPCH=1), and loads the engines of
# deploy/compose/reference-data.yaml.
FROM python:3.12.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.12.12 /uv /bin/uv

ENV UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
# The TPC-H generator is a DuckDB extension under the TPC End User License Agreement, which allows its
# use only on machines the team controls: the image holds it only when built with WITH_TPCH=1, and then
# installs it at build time so a load needs no network.
ARG WITH_TPCH=0
RUN if [ "$WITH_TPCH" = "1" ]; then /opt/venv/bin/python -c "import duckdb; duckdb.connect().execute('INSTALL tpch')"; fi
COPY refdata ./refdata

ENTRYPOINT ["/opt/venv/bin/python", "-m", "refdata.cli"]
CMD ["load", "--out", "/refdata"]
