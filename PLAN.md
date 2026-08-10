# SonarQube MCP Server — Java → Python/FastAPI Port

## 0. Executive summary

Faithful port of `SonarSource/sonarqube-mcp-server` (277 Java files, ~18.6K LOC,
Java 21, Gradle) to an enterprise-ready Python 3.12 project using:

- **`venv`** for isolation
- **`fastapi` + `uvicorn`** for the HTTP MCP transport
- **`mcp` (official Model Context Protocol Python SDK)** for stdio + protocol schema
- **`httpx`** for the outbound SonarQube REST client
- **`pydantic` v2** for typed request/response models (replaces Java `record` + Gson)
- **`structlog`** for logging (replaces logback)
- **`pytest` + `pytest-asyncio` + `respx`** for tests (replaces JUnit + Wiremock)

Structure of the ported repo (target working dir `/home/lordofwizard/code/py/sonarqubemcp-py`):

```
sonarqubemcp-py/
├── PLAN.md                     ← this file
├── source-repo/                ← upstream Java source (reference only, gitignored)
├── venv/                       ← Python virtualenv (gitignored)
├── pyproject.toml              ← project metadata + deps (uses PEP 621)
├── README.md
├── Dockerfile
├── .env.example
├── src/sonarqube_mcp/
│   ├── __init__.py
│   ├── __main__.py             ← entrypoint (was SonarQubeMcpServer.main)
│   ├── server.py               ← SonarQubeMcpServer core wiring
│   ├── config.py               ← McpServerLaunchConfiguration
│   ├── logging.py              ← McpLogger
│   ├── version_check.py        ← SonarQubeVersionChecker
│   ├── analytics/              ← AnalyticsService + client + envelope
│   ├── authentication/         ← AuthMode + FastAPI dependency-based filter
│   ├── bridge/                 ← SonarQubeIdeBridgeClient
│   ├── client/                 ← Proxied MCP client mgmt
│   ├── http/                   ← Outbound HttpClient (httpx wrapper)
│   ├── analysis/               ← LanguageUtils (analyzer-independent helpers)
│   ├── slcore/                 ← BackendService stub (see §8)
│   ├── plugins/                ← PluginsSynchronizer (limited — see §8)
│   ├── serverapi/              ← REST API clients, one submodule per Java package
│   │   ├── helper.py           ← ServerApiHelper
│   │   ├── endpoint_params.py
│   │   ├── url_builder.py
│   │   ├── exception.py
│   │   ├── server_api.py       ← ServerApi facade
│   │   ├── issues/
│   │   ├── hotspots/
│   │   ├── rules/
│   │   ├── projects/
│   │   ├── quality_gates/
│   │   ├── quality_profiles/
│   │   ├── components/
│   │   ├── measures/
│   │   ├── metrics/
│   │   ├── sources/
│   │   ├── duplications/
│   │   ├── languages/
│   │   ├── plugins/
│   │   ├── system/
│   │   ├── users/
│   │   ├── organizations/
│   │   ├── views/
│   │   ├── enterprises/
│   │   ├── webhooks/
│   │   ├── branches/
│   │   ├── pullrequests/
│   │   ├── features/
│   │   ├── sca/
│   │   ├── cag/
│   │   ├── a3s/
│   │   └── agenticreadiness/
│   ├── tools/                  ← Tool base + schema builder + all tool impls
│   │   ├── base.py             ← Tool, Arguments, Result, ToolCategory
│   │   ├── executor.py         ← ToolExecutor
│   │   ├── parameters.py       ← ToolParameters constants
│   │   ├── schema_builder.py   ← SchemaToolBuilder (pydantic → JSONSchema)
│   │   ├── branch_pr_context.py
│   │   ├── name_validator.py
│   │   ├── exceptions.py
│   │   ├── analysis/           (9 tools)
│   │   ├── issues/             (2 tools)
│   │   ├── hotspots/           (3 tools)
│   │   ├── rules/              (1 tool)
│   │   ├── projects/           (1 tool)
│   │   ├── quality_gates/      (2 tools)
│   │   ├── languages/          (1 tool)
│   │   ├── measures/           (2 tools)
│   │   ├── metrics/            (1 tool)
│   │   ├── sources/            (3 tools)
│   │   ├── duplications/       (2 tools)
│   │   ├── portfolios/         (1 tool)
│   │   ├── system/             (5 tools)
│   │   ├── webhooks/           (2 tools)
│   │   ├── dependencyrisks/    (1 tool)
│   │   ├── branches/           (1 tool)
│   │   ├── pullrequests/       (1 tool)
│   │   ├── agenticreadiness/   (3 tools)
│   │   └── proxied/            (proxied MCP tool adapter)
│   └── transport/
│       ├── stdio.py            ← wraps mcp SDK's stdio_server()
│       ├── http.py             ← FastAPI app hosting the /mcp endpoint
│       ├── security_filter.py  ← origin/host validation middleware
│       ├── auth_filter.py      ← token extraction + auth middleware
│       ├── error_handler.py    ← global exception → JSON-RPC error
│       ├── json_mappers.py     ← shared JSON encoders
│       └── per_request_filter.py ← per-request tool filtering
├── tests/
│   ├── conftest.py
│   ├── harness/                ← in-memory MCP test client (ports SonarQubeMcpServerTestHarness)
│   │   ├── mock_web_server.py
│   │   └── mcp_test_client.py
│   ├── unit/                   ← 1:1 with Java unit tests
│   └── integration/            ← HTTP/HTTPS/auth/transport tests
├── resources/
│   ├── logback.xml             ← retained as reference (unused)
│   └── proxied-mcp-servers.json ← default proxied server config
└── scripts/
    ├── docker-entrypoint.sh
    └── install-certificates.sh
```

## 1. Scope of this port

**In scope (must translate faithfully):**

| Area | Java files | Est. LOC | Notes |
|---|---|---|---|
| Configuration | 1 | ~560 | Env-var driven, straight port |
| Logging | 1 | ~100 | structlog + rotating file handler |
| HTTP outbound client | 6 | ~500 | Replace Apache HC5 with httpx |
| Server API (25 sub-APIs, ~121 files) | 121 | ~4.5k | REST client per Java class |
| Tools framework | ~10 | ~800 | Tool, Arguments, Result, SchemaBuilder |
| Tools (108 files across 21 categories) | 108 | ~5k | 1:1 tool port |
| Auth (Bearer/OAuth token modes) | 3 | ~400 | FastAPI dependency + middleware |
| Transport (stdio + HTTP + HTTPS) | 7 | ~900 | FastAPI + mcp SDK |
| Analytics/telemetry | 8 | ~500 | httpx client to analytics endpoint |
| Bridge (SonarQube for IDE) | 2 | ~200 | httpx client |
| Version check | 1 | ~100 | Straight port |
| Proxied MCP servers | 6 | ~600 | Uses mcp SDK client to sub-servers |
| Tests | 99 | ~7k | pytest port |

**Out-of-scope / stubbed (Java-only deps, see §8):**

- `slcore.BackendService` — real integration with `sonarlint-core` (Java-only).
  We ship a stub that returns `SonarLintUnavailableError` on analyzer-dependent
  calls. The `AnalyzeCodeSnippetTool` will return a clear error message noting
  local analysis is unavailable in this port (until SonarLint Core has Python
  bindings or is exec'd out-of-process).
- `plugins.PluginsSynchronizer` — the file/hash sync logic ports directly, but the
  returned analyzer set is never wired into a running Java sonarlint backend, so
  the download becomes a no-op unless local analysis is enabled.
- `AnalyzeFileListTool` + `ToggleAutomaticAnalysisTool` — depend on IDE bridge
  reaching SonarQube for IDE (a Java IDE plugin). Ported but only functional if
  the IDE bridge process is running externally.
- `RunAdvancedCodeAnalysisTool` — Uses the A3S REST API; that part is fine; but
  the underlying "run local analysis + upload" path shares SL Core dependencies.

Every stubbed area gets a clear runtime error with an env-var override for those
who deploy the Java sidecar.

## 2. Python dependency mapping (pyproject.toml)

```toml
[project]
name = "sonarqube-mcp-server"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.32",
  "mcp>=1.2.0",                  # official MCP Python SDK (stdio + streamable HTTP)
  "httpx[http2]>=0.27",
  "pydantic>=2.9",
  "pydantic-settings>=2.5",
  "structlog>=24.4",
  "python-json-logger>=2.0",
  "anyio>=4.6",
  "typing-extensions>=4.12",
  "orjson>=3.10",
  "certifi>=2024.8",
  "python-multipart>=0.0.12",    # form-urlencoded for do_transition
  "click>=8.1",                  # CLI wrapper
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3",
  "pytest-asyncio>=0.24",
  "pytest-cov>=5.0",
  "respx>=0.21",                 # httpx-native HTTP mocking (Wiremock replacement)
  "pytest-httpserver>=1.1",      # real localhost server for MCP integration tests
  "ruff>=0.7",
  "mypy>=1.13",
  "types-requests",
]
```

Java → Python direct mapping table:

| Java lib | Python replacement |
|---|---|
| `io.modelcontextprotocol` (MCP Java SDK) | `mcp` (Python MCP SDK) |
| Apache HttpClient 5 + `sslcontext-kickstart` | `httpx` + built-in `ssl`/`certifi` |
| Jetty 12 + jakarta.servlet | `fastapi` + `uvicorn` |
| Gson | `pydantic` + `orjson` |
| logback + slf4j | `structlog` + logging.handlers.TimedRotatingFileHandler |
| Jackson (`ObjectMapper`) | `pydantic` + `orjson` |
| Guava annotations | drop (no-op) |
| JUnit + AssertJ + Awaitility + Mockito | pytest + pytest-asyncio + tenacity + unittest.mock |
| Wiremock jetty12 | `respx` (unit) / `pytest-httpserver` (integration) |
| `jsonschema-generator` | `pydantic.TypeAdapter().json_schema()` |
| `commons-lang3` / `commons-text` | stdlib |
| `commons-codec` (DigestUtils) | `hashlib` |
| `commons-io` (FileUtils) | `shutil` / `pathlib` |
| `sonarlint-core` (Java RPC) | **stub — see §8** |

## 3. Enterprise-readiness checklist

Deliverables in every phase that add up to "enterprise ready":

- [ ] Typed config via `pydantic-settings` (env + `.env` file)
- [ ] Health endpoint (`/healthz`, `/readyz`) alongside `/mcp`
- [ ] Structured JSON logging with correlation ids per request
- [ ] Prometheus-style `/metrics` endpoint (behind a flag) — new for the Python port
- [ ] Global exception handler → JSON-RPC error frame (never leak stack traces)
- [ ] Graceful shutdown (SIGTERM/SIGINT via anyio)
- [ ] Dockerfile with non-root user + read-only FS + healthcheck
- [ ] Multi-stage Docker build with `uv` for reproducible installs
- [ ] `pyproject.toml` with pinned constraints + `uv.lock`
- [ ] `ruff` + `mypy` in strict mode gating CI
- [ ] `pytest` with coverage gate (aim ≥ 80% for ported modules)
- [ ] README with operator quickstart, env-var reference, and a
      "differences from upstream" section
- [ ] `.dockerignore`, `.gitignore`, `.env.example`
- [ ] Semantic version pinning to upstream (record source SHA in `__version__`)

## 4. Phase breakdown (each phase = one sonnet subagent)

Phases are ordered so every phase has its dependencies already ported.
Each subagent receives:
- absolute path to the source Java files it must port,
- absolute path to the destination Python file(s),
- the relevant sections of PLAN.md,
- the constraint "translate as-is; do not redesign business logic".

### Phase A — Project skeleton  *(single small agent)*
Creates the venv, `pyproject.toml`, `.gitignore`, `.env.example`, `.dockerignore`,
package skeleton with empty `__init__.py`s, `README.md` stub, and a `ruff`/`mypy`
config. Installs deps into `venv/`. No business logic.

### Phase B — Foundation utilities
Port in this order (each file below is one deliverable):
1. `src/sonarqube_mcp/logging.py` ← `log/McpLogger.java`
2. `src/sonarqube_mcp/serverapi/exception.py` ← `serverapi/exception/*.java`
3. `src/sonarqube_mcp/tools/exceptions.py` ← `tools/exception/*.java`
4. `src/sonarqube_mcp/serverapi/url_builder.py` ← `serverapi/UrlBuilder.java`
5. `src/sonarqube_mcp/serverapi/endpoint_params.py` ← `serverapi/EndpointParams.java`
6. `src/sonarqube_mcp/http/client.py` ← `http/HttpClient*.java`, `http/HttpResponse.java`, `http/RedirectInterceptor.java`, `http/HttpClientProvider.java`
7. `src/sonarqube_mcp/analysis/language_utils.py` ← `analysis/LanguageUtils.java`
8. `src/sonarqube_mcp/config.py` ← `configuration/McpServerLaunchConfiguration.java`
9. `src/sonarqube_mcp/authentication/auth_mode.py` ← `authentication/AuthMode.java`
10. `src/sonarqube_mcp/tools/parameters.py` ← `tools/ToolParameters.java`
11. `src/sonarqube_mcp/tools/base.py` ← `tools/Tool.java` + `tools/ToolCategory.java`
12. `src/sonarqube_mcp/tools/schema_builder.py` ← `tools/SchemaToolBuilder.java` + `tools/SchemaUtils.java`
13. `src/sonarqube_mcp/tools/name_validator.py` ← `tools/ToolNameValidator.java`
14. `src/sonarqube_mcp/tools/branch_pr_context.py` ← `tools/BranchPullRequestContext.java`
15. `src/sonarqube_mcp/serverapi/helper.py` ← `serverapi/ServerApiHelper.java`
16. `src/sonarqube_mcp/serverapi/provider.py` ← `serverapi/ServerApiProvider.java`
17. `src/sonarqube_mcp/version_check.py` ← `SonarQubeVersionChecker.java`

### Phase C — Server API clients (five parallel sonnet agents by domain)
Group the 25 subpackages under `serverapi/` for parallelism. Each agent ports one
group including its `response/` DTOs (as pydantic `BaseModel`s) and its API class.

- **C.1 Core (issues/hotspots/rules)** — `issues`, `hotspots`, `rules`
- **C.2 Projects & structure (components/branches/pullrequests/organizations/users/features)** — `components`, `branches`, `pullrequests`, `organizations`, `users`, `features`
- **C.3 Quality (quality_gates/quality_profiles/measures/metrics/duplications/sources/languages)** — `qualitygates`, `qualityprofiles`, `measures`, `metrics`, `duplications`, `sources`, `languages`
- **C.4 Ops (system/plugins/webhooks/views/enterprises)** — `system`, `plugins`, `webhooks`, `views`, `enterprises`
- **C.5 Advanced (sca/cag/a3s/agenticreadiness)** — `sca`, `cag`, `a3s`, `agenticreadiness`

Then a small integration agent writes `serverapi/server_api.py` (the facade) —
the single place that wires all clients together.

### Phase D — Tools (five parallel sonnet agents by category)
Same split-per-domain approach.

- **D.1** — `issues`, `hotspots`, `rules`, `projects`
- **D.2** — `quality_gates`, `languages`, `measures`, `metrics`, `duplications`, `sources`
- **D.3** — `system`, `webhooks`, `portfolios`, `branches`, `pullrequests`, `dependencyrisks`
- **D.4** — `analysis` (9 tools — the SLCore-dependent ones return `SonarLintUnavailableError`)
- **D.5** — `agenticreadiness`, `enterprises`, `proxied`

Then `src/sonarqube_mcp/tools/executor.py` ← `tools/ToolExecutor.java`.

### Phase E — Analytics + Bridge + Proxied MCP client + SLCore stub
- `analytics/` (8 Java files → ~5 Python files)
- `bridge/SonarQubeIdeBridgeClient.java` → `bridge/ide_bridge.py`
- `client/` (proxied MCP servers) → `client/` (uses `mcp.client.stdio`)
- `slcore/backend_service.py` — **stub with feature-flagged degradation**
  (documented behaviour: returns `NotImplementedError` wrapped as
  `SonarLintUnavailableError` on any analysis call; startup + shutdown are no-ops
  that log "SonarLint Core unavailable in Python port")
- `plugins/plugins_synchronizer.py` — ports the download/hash/cleanup logic; the
  returned `AnalyzersAndLanguagesEnabled` is consumed only when the (stubbed)
  backend is enabled.

### Phase F — Transports
- `transport/stdio.py` — wraps `mcp.server.stdio` with our `ToolExecutor` and
  registered tools.
- `transport/http.py` — FastAPI app exposing:
  - `POST /mcp` — MCP streamable HTTP (delegates to `mcp.server.streamable_http`)
  - `GET /healthz`, `GET /readyz`
  - `GET /metrics` (optional, behind `SONARQUBE_METRICS_ENABLED`)
- `transport/auth_filter.py` — FastAPI dependency that parses `Authorization: Bearer`,
  populates a per-request `TransportContext` (org, toolsets, read-only, token).
- `transport/security_filter.py` — Starlette middleware (origin + Host validation,
  same rules as `McpSecurityFilter.java`).
- `transport/error_handler.py` — global exception handler.
- `transport/per_request_filter.py` — per-request tool visibility filter.
- `transport/json_mappers.py` — orjson config.

### Phase G — Server wiring + entrypoint
- `src/sonarqube_mcp/server.py` ← `SonarQubeMcpServer.java` (main wiring class)
- `src/sonarqube_mcp/__main__.py` ← `main()` — reads env → dispatches to stdio/HTTP
- Signal handling (SIGTERM/SIGINT) via anyio

### Phase H — Tests
Port `src/test/java/...` (99 files) into `tests/`. Priorities in order:
1. Harness — `MockWebServer`, `SonarQubeMcpServerTestHarness`, `InMemoryClientTransport`
2. Unit tests for `serverapi/` (largest bang for buck)
3. Unit tests for `tools/`
4. Auth + transport integration tests
5. `SonarQubeMcpServerGenericTest` — end-to-end
6. Skip: tests that exercise the SL Core backend; mark as `xfail(reason="SLCore unavailable in Python port")`

### Phase I — Packaging + docs + Docker
- Dockerfile (multi-stage, non-root, distroless-python or debian-slim)
- `scripts/docker-entrypoint.sh` (port shell script as-is)
- `scripts/install-certificates.sh`
- `README.md` — operator docs (env-var reference, HTTP vs stdio, deployment)
- `README.md` — clearly-labeled "Differences from upstream Java version" section
- `.github/workflows/ci.yml` — ruff + mypy + pytest
- `.env.example` — every SONARQUBE_* variable documented

## 5. Order of execution (dependency DAG)

```
A (skeleton) ── B (foundation) ─┬── C.1 ─┐
                                 ├── C.2 ─┤
                                 ├── C.3 ─┤── facade ── D.1..5 ── E ── F ── G ── H ── I
                                 ├── C.4 ─┤
                                 └── C.5 ─┘
```

Phases A → B → C(parallel) → facade → D(parallel) → E → F → G → H → I.
Total sonnet-agent invocations: **~20** (1 + 1 + 5 + 1 + 5 + 1 + 1 + 1 + 1 + 1 + 2).

## 6. Contract given to each sonnet subagent

Every spawned agent gets a self-contained prompt containing:

1. **Context section** — one-paragraph project summary + link to PLAN.md.
2. **Goal section** — exact list of Java source files to read, exact list of
   Python files to create, expected public names.
3. **Rules section**:
   - Translate as-is; do NOT redesign, refactor, add features, or add new abstractions.
   - Preserve Java identifier names as Python snake_case equivalents.
   - Class-name preservation (e.g. `SearchIssuesTool` → `SearchIssuesTool`).
   - Public methods and field names must round-trip: `getFooBar()` → `foo_bar` property or method.
   - Use `pydantic.BaseModel` for every Java `record`.
   - Type-annotate every function; no `Any` unless the Java uses `Object`.
   - No `print`; use `logger = structlog.get_logger(__name__)`.
   - Do not add TODO comments — implement or raise `NotImplementedError`.
4. **Verification section** — command(s) to run (`ruff check`, `mypy`, targeted `pytest`).
5. **Output size cap** — instruct the agent to keep its summary under 300 words.

## 7. Verification strategy

After each phase completes, the main agent (me) will:
1. Read the agent's summary.
2. Spot-check ≥3 files it wrote to verify they exist and match the Java behavior.
3. Run `ruff check` + `mypy` on the changed subpackage.
4. Run any `pytest` tests that already cover that subpackage.
5. Only mark the phase task `completed` when all four pass.

## 8. Handling Java-only dependencies (SonarLint Core)

**Problem:** The Java project depends on `org.sonarsource.sonarlint.core.*`, which
runs the SonarQube analyzers (`*.jar` plugin files) in-process to analyze code
snippets locally. There is no Python binding for SonarLint Core.

**Decision (baked into the port):**

- `slcore.BackendService` becomes a `SonarLintCoreStub` class that:
  - implements the full method surface (so the rest of the codebase compiles);
  - each analyzer call raises `SonarLintUnavailableError` (a subclass of
    `RuntimeError` with a clear message);
  - `initialize()`, `shutdown()`, `notify_*()` methods are no-ops that log at INFO.

- `AnalyzeCodeSnippetTool.execute()` returns a `Tool.Result.failure(...)` with
  message: `"Local code analysis is not available in this Python port of the
  MCP server. Please use the upstream Java version (docker.io/sonarsource/sonarqube-mcp-server)
  or run a SonarQube scanner separately."`.

- `PluginsSynchronizer` still ports; the download logic is useful for testing.
  When `SONARQUBE_ENABLE_LOCAL_ANALYSIS=true` and a stub subprocess bridge is
  configured, we hand the download list to it; otherwise download is skipped.

- The `AnalyzeFileListTool` + `ToggleAutomaticAnalysisTool` (which talk to the
  SonarQube for IDE bridge via HTTP) work unchanged — they don't touch SLCore.

- The `RunAdvancedCodeAnalysisTool` uses the A3S REST API; the port covers the
  REST calls. Anything that requires uploading local scan results is stubbed.

This is documented in the README's "Differences from upstream" section.

## 9. Non-goals (explicit)

- We do NOT port the Gradle build, the Artifactory publishing config, the
  signing config, or the CycloneDX SBOM generation.
- We do NOT port the license-header machinery (SonarSource-specific).
- We do NOT re-implement SonarLint Core in Python.
- We do NOT change public behaviour, tool names, response schemas, or env-var
  names — that would break clients.
- We do NOT introduce a database, ORM, or persistent storage beyond the local
  file cache that already exists (`STORAGE_PATH`).

## 10. Risks

| Risk | Mitigation |
|---|---|
| Python MCP SDK schema differs from Java SDK's | Add adapter layer in `tools/schema_builder.py`; verify with round-trip tests |
| Response DTOs mis-typed (Gson lenient vs Pydantic strict) | Set `model_config = ConfigDict(extra="ignore")` on all response models |
| Analyzer JARs cannot execute | Documented + degraded gracefully (see §8) |
| Streamable HTTP transport in `mcp` SDK is unstable | Fall back to hand-rolled JSON-RPC over SSE if needed; both are behind FastAPI |
| Tests need Java-only Wiremock features | Replace with `respx` for httpx + `pytest-httpserver` for real requests |
| Volume of code (18.6k LOC → ~15k LOC Python) | Phased delivery; parallelize independent Server API groups |

## 11. Success criteria

- `docker build .` succeeds.
- `docker run -e SONARQUBE_TOKEN=... -e SONARQUBE_ORG=... sonarqube-mcp-py` starts, listens on 8080/HTTP, serves `/mcp` and `/healthz`.
- `python -m sonarqube_mcp` in stdio mode + `mcp` inspector list all non-analyzer tools.
- `pytest` passes with ≥80% coverage on non-slcore modules.
- `ruff check` and `mypy --strict` are clean.
- All env vars from the Java version work with identical semantics (except the ones documented in "Differences").
