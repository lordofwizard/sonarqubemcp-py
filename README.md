# SonarQube MCP Server — Python port

A faithful Python translation of [SonarSource/sonarqube-mcp-server](https://github.com/SonarSource/sonarqube-mcp-server) built on **FastAPI** and the official **`mcp`** Python SDK. Exposes SonarQube Server / SonarQube Cloud data and operations as MCP tools over stdio or HTTP.

- 25 SonarQube REST API clients (`serverapi/`)
- 38 MCP tools across 20 categories (`tools/`)
- Stdio + streamable-HTTP transports
- Bearer-token auth, HTTPS, origin/host security filter
- Analytics telemetry, proxied MCP servers (CAG), IDE bridge
- Type-annotated (strict mypy), lint-clean (ruff)

See `PLAN.md` for the full conversion plan, phase breakdown, and design decisions.

## Quick start

### stdio (for MCP clients like Claude Desktop, VS Code, Cursor)

```bash
python -m venv venv
source venv/bin/activate
pip install -e '.[dev]'

STORAGE_PATH=/tmp/sqmcp \
SONARQUBE_TOKEN=<your token> \
SONARQUBE_ORG=<your org> \
sonarqube-mcp
```

### HTTP (multi-tenant)

```bash
STORAGE_PATH=/tmp/sqmcp \
SONARQUBE_TRANSPORT=http \
SONARQUBE_HTTP_PORT=8080 \
SONARQUBE_HTTP_HOST=127.0.0.1 \
sonarqube-mcp
```

- `POST /mcp` — MCP streamable-HTTP endpoint (`Authorization: Bearer <token>` required)
- `GET /healthz` — liveness (always 200)
- `GET /readyz` — readiness (200 when at least one tool is registered)
- `GET /metrics` — basic counters (enabled via `SONARQUBE_METRICS_ENABLED=true`)

### Docker

```bash
docker build -t sonarqube-mcp-py .
docker run --rm -it \
  -e SONARQUBE_TRANSPORT=http \
  -e SONARQUBE_HTTP_HOST=0.0.0.0 \
  -e SONARQUBE_ORG=my-org \
  -p 8080:8080 \
  sonarqube-mcp-py
```

Mount `/usr/local/share/ca-certificates/*.crt` to inject enterprise CA certificates at startup.

## Environment variables

See `.env.example` for the full reference. Highlights:

| Variable | Description |
|---|---|
| `STORAGE_PATH` | Required. Local cache directory. |
| `SONARQUBE_TOKEN` | Required in stdio mode. |
| `SONARQUBE_ORG` | SonarQube Cloud organization key. |
| `SONARQUBE_URL` | Server URL for SonarQube Server. |
| `SONARQUBE_TRANSPORT` | `http`, `https`, or empty (default: stdio). |
| `SONARQUBE_HTTP_PORT` | Default 8080. |
| `SONARQUBE_HTTP_HOST` | Default `127.0.0.1`. |
| `SONARQUBE_HTTPS_KEYSTORE_PATH` | PKCS12 or PEM keystore for HTTPS. |
| `SONARQUBE_TOOLSETS` | Comma-separated tool categories to enable. |
| `SONARQUBE_READ_ONLY` | `true` to hide mutating tools. |
| `SONARQUBE_PROJECT_KEY` | Default project key applied when a tool call omits it. |
| `TELEMETRY_DISABLED` | `true` to disable analytics. |
| `SONARQUBE_METRICS_ENABLED` | `true` to expose `/metrics`. |

## Development

```bash
# Lint + type check
venv/bin/ruff check src tests
venv/bin/mypy src

# Tests
venv/bin/pytest -q
```

## Differences from the upstream Java version

The Python port is faithful, but a few things behave differently by design:

- **Local code analysis is unavailable.** The Java version embeds SonarLint Core to run analyzer plugins (`*.jar`) in-process. There is no Python equivalent. `analyze_code_snippet` returns a clear error message; use the upstream Java image or run a SonarQube scanner separately when you need local analysis. `analyze_file_list` and `toggle_automatic_analysis` still work because they delegate to the SonarQube for IDE bridge over HTTP.
- **Advanced code analysis (A3S)** uses the same SonarLint-Core path for local scanning; the REST portion works, but the upload of local scan results is stubbed.
- **HTTPS keystores.** The Java default is PKCS12. Python natively wants PEM. The port accepts both — PKCS12 is converted to PEM in-memory at startup via the `cryptography` package (optional install).
- **Signals.** SIGTERM/SIGINT trigger `SonarQubeMcpServer.shutdown()` via `signal.signal`. Under Docker, `tini` is used as PID 1 so signals reach Python correctly.
- **Storage layout** is unchanged (`STORAGE_PATH/logs/`, `STORAGE_PATH/plugins/`). Plugin downloads still occur when configured, but the downloaded JARs are never executed (no SonarLint Core).
- **No embedded SonarQube analyzer JARs.** The Docker image is ~150 MB vs the Java image's ~500 MB.
- **No CycloneDX SBOM, no Artifactory publishing, no license-header enforcement.** These are SonarSource-specific build concerns.

## Status

Under active port. Phases A–G (foundation, server-api, tools, analytics, transports, wiring) are complete; Phase H (tests) and Phase I (docker + docs) are landing now. See `PLAN.md` for the full roadmap and `PLAN.md` §11 for the success criteria.

## License

SSAL v1 (Sonar Source-Available License), matching the upstream. See `LICENSE`.
