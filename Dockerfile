# SonarQube MCP Server (Python port)
# Multi-stage build: builder installs deps into a venv; runtime image is minimal.

FROM python:3.12-slim-bookworm AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY pyproject.toml README.md ./
COPY src ./src
COPY resources ./resources

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip \
    && pip install .


FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    STORAGE_PATH=/app/storage \
    SONARQUBE_MCP_IN_CONTAINER=true

RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        sudo \
        tini \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r appgroup && useradd -r -g appgroup -m -d /home/appuser appuser \
    && mkdir -p /app/storage /app/mcp-workspace /usr/local/share/ca-certificates \
    && chown -R appuser:appgroup /app /home/appuser \
    && echo "appuser ALL=(ALL) NOPASSWD: /usr/sbin/update-ca-certificates" > /etc/sudoers.d/appuser \
    && chmod 0440 /etc/sudoers.d/appuser

COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appgroup --chmod=755 scripts/install-certificates.sh /usr/local/bin/install-certificates
COPY --chown=appuser:appgroup --chmod=755 scripts/docker-entrypoint.sh /usr/local/bin/docker-entrypoint
COPY --chown=appuser:appgroup resources /app/resources

WORKDIR /app
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3).status == 200 else 1)" || exit 1

LABEL io.modelcontextprotocol.server.name="io.github.SonarSource/sonarqube-mcp-server"
LABEL org.opencontainers.image.source="https://github.com/SonarSource/sonarqube-mcp-server"
LABEL org.opencontainers.image.description="SonarQube MCP Server (Python port)"

ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/docker-entrypoint"]
