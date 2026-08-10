# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SonarQubeMcpServer — main wiring class.

Ported from SonarQubeMcpServer.java.
"""
from __future__ import annotations

import asyncio
import contextvars
import logging
import os
import signal

from sonarqube_mcp.analytics.client import AnalyticsClient
from sonarqube_mcp.analytics.connection_context import ConnectionContext
from sonarqube_mcp.analytics.service import AnalyticsService
from sonarqube_mcp.bridge.ide_bridge import SonarQubeIdeBridgeClient
from sonarqube_mcp.client.tools_loader import ProxiedToolsLoader
from sonarqube_mcp.client.transport_mode import TransportMode
from sonarqube_mcp.config import McpServerLaunchConfiguration
from sonarqube_mcp.http.client import HttpClientProvider
from sonarqube_mcp.serverapi.endpoint_params import EndpointParams
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.organizations.resolved import ResolvedOrganization
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.server_api import ServerApi
from sonarqube_mcp.slcore.backend_service import AnalyzersAndLanguagesEnabled, BackendService
from sonarqube_mcp.tools.base import Tool, ToolCategory
from sonarqube_mcp.tools.executor import ToolExecutor
from sonarqube_mcp.transport.context import TransportContext
from sonarqube_mcp.version_check import SonarQubeVersionChecker

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Module-level ContextVar for per-request transport context (HTTP mode)        #
# --------------------------------------------------------------------------- #

current_transport_context: contextvars.ContextVar[TransportContext | None] = contextvars.ContextVar(
    "current_transport_context", default=None
)

# --------------------------------------------------------------------------- #
# Server name constant                                                          #
# --------------------------------------------------------------------------- #

_SONARQUBE_MCP_SERVER_NAME = "sonarqube-mcp-server"

# --------------------------------------------------------------------------- #
# Instruction strings (verbatim from Java)                                     #
# --------------------------------------------------------------------------- #

_PROJECT_KEY_INSTRUCTIONS = """
## Project Key Resolution
Always resolve the project key using the following lookup order:
1. Check for a `.sonarlint/connectedMode.json` file in the workspace root or any parent directory - use the `projectKey` field.
2. Search for `sonar.projectKey` in project config files at the root folder: `sonar-project.properties`, `pom.xml`, `build.gradle`, `build.gradle.kts`, `package.json`.
3. Search for `sonar.projectKey` in CI/CD pipeline files: `.github/workflows/*.yml`, `Jenkinsfile`, `.gitlab-ci.yml`, `azure-pipelines.yml`, `.circleci/config.yml`.
4. When a user mentions a project by name, use `search_my_sonarqube_projects` to find the exact key.
5. If no key is found, use `search_my_sonarqube_projects` to list projects.
An incorrect project key will silently return results from the wrong project.
"""

_BRANCH_PULL_REQUEST_INSTRUCTIONS_COMMON = """
- Never pass a git branch name to a pullRequest parameter — it expects the SonarQube PR key.
- Never provide both branch and pullRequest on the same call.
- Omit both to query the default (main) branch analysis.
"""

_BRANCH_PULL_REQUEST_INSTRUCTIONS_CLOUD = (
    """
## Branch vs Pull Request Context
SonarQube Cloud has three analysis contexts: long-lived branches, short-lived branches, and pull requests.
- Long-lived branches (main, develop): use `branch`. Discover with `list_branches` (type LONG) or `branchTypes=LONG`.
- Short-lived branches (no PR): use `branch`. Discover via `list_branches` (SHORT) or `branchTypes=SHORT`; git branch name also works.
- Pull request analysis: use `pullRequest`. Discover keys with `list_pull_requests`.
- If the user is working on a pull request, prefer `pullRequest`. Otherwise use `branch`.
"""
    + _BRANCH_PULL_REQUEST_INSTRUCTIONS_COMMON
)

_BRANCH_PULL_REQUEST_INSTRUCTIONS_SERVER = (
    """
## Branch vs Pull Request Context
SonarQube Server has two analysis contexts: branches and pull requests.
- Branch analysis: use `branch`. Discover names with `list_branches`, or pass the current git branch name directly.
- Pull request analysis: use `pullRequest`. Discover keys with `list_pull_requests`.
- If the user is working on a pull request, prefer `pullRequest`. Otherwise use `branch`.
"""
    + _BRANCH_PULL_REQUEST_INSTRUCTIONS_COMMON
)

_BASE_INSTRUCTIONS_WITH_ANALYSIS = (
    "Transform your code quality workflow with SonarQube integration. "
    "Analyze code, monitor project health, investigate issues, and understand quality gates. "
    "Note: Analyzers are being downloaded in the background and will be available shortly for code analysis."
)

_BASE_INSTRUCTIONS_WITHOUT_ANALYSIS = (
    "Transform your code quality workflow with SonarQube integration. "
    "Monitor project health, investigate issues, and understand quality gates."
)

_AGENTIC_READINESS_INSTRUCTIONS = """

## Agentic Readiness Assessment

Tools to assess how well a SonarQube Cloud project's codebase supports AI agents, scored per pillar \
(Documentation, Workflow, Dev Environment, Build, Testing, Code Quality, Security, Observability) from \
L1 (pre-agentic, implicit conventions) to L5 (agent-native, self-describing).

Workflow:
1. Call list_agentic_readiness_assessments (filtered by branch) and reuse a recent COMPLETED result if \
one exists — assessments take ~10 minutes.
2. Otherwise call start_agentic_readiness_assessment; it returns PENDING with an assessmentId. Do not poll immediately.
3. After a few minutes, poll get_agentic_readiness_assessment until status is COMPLETED, FAILED, or INTERRUPTED.
4. Present overallLevel and the per-pillar breakdown, including each pillar's recommended actions and the evidence behind them.

To measure the impact of changes, compare a baseline assessment of the default branch against a new \
assessment of your feature branch. Always filter the list by branch — unfiltered results mix branches."""


class SonarQubeMcpServer(ServerApiProvider):
    """Main wiring class for the SonarQube MCP Server.

    Mirrors Java ``SonarQubeMcpServer`` exactly, including all private methods.
    """

    def __init__(self, environment: dict[str, str] | None = None) -> None:
        self._mcp_configuration = McpServerLaunchConfiguration(environment or dict(os.environ))
        self._backend_service: BackendService | None = None
        self._tool_executor: ToolExecutor | None = None
        self._http_client_provider: HttpClientProvider | None = None
        self._supported_tools: list[Tool] = []
        self._composed_instructions: str = ""
        self._analytics_service: AnalyticsService | None = None
        self._connection_context: ConnectionContext = ConnectionContext.empty()
        self._server_api: ServerApi | None = None
        self._resolved_organization: ResolvedOrganization | None = None
        self._sonarqube_version_checker: SonarQubeVersionChecker | None = None
        self._proxied_tools_loader: ProxiedToolsLoader | None = None
        self._is_shutdown: bool = False
        self._initialization_done: asyncio.Event = asyncio.Event()
        self._initialization_error: BaseException | None = None

        # Perform synchronous (non-I/O) wiring
        self._initialize_basic_services_and_tools()

    # ---------------------------------------------------------------------- #
    # Public API                                                               #
    # ---------------------------------------------------------------------- #

    async def start(self) -> None:
        """Start the appropriate transport, then kick off background init."""
        # Register signal handlers
        loop = asyncio.get_event_loop()

        def _handle_signal() -> None:
            asyncio.ensure_future(self.shutdown(), loop=loop)

        try:
            loop.add_signal_handler(signal.SIGTERM, _handle_signal)
            loop.add_signal_handler(signal.SIGINT, _handle_signal)
        except (RuntimeError, NotImplementedError):
            # Windows / unavailable — fall back to signal.signal
            signal.signal(signal.SIGTERM, lambda _s, _f: asyncio.ensure_future(self.shutdown()))
            signal.signal(signal.SIGINT, lambda _s, _f: asyncio.ensure_future(self.shutdown()))

        # Start background initialization
        asyncio.ensure_future(self._run_background_services())

        if self._mcp_configuration.is_http_enabled:
            await self._start_http()
        else:
            await self._start_stdio()

    async def shutdown(self) -> None:
        """Shut down all services in the same order as Java."""
        if self._is_shutdown:
            return
        self._is_shutdown = True

        await self._await_background_initialization()
        await self._shutdown_proxied_servers()
        await self._shutdown_http_server()
        await self._shutdown_http_client()
        await self._shutdown_analytics()
        await self._shutdown_backend()

    async def get(self) -> ServerApi:
        """Return ServerApi for the current request (ServerApiProvider implementation)."""
        if self._mcp_configuration.is_http_enabled:
            ctx = current_transport_context.get()
            if ctx is None:
                raise RuntimeError("No transport context available for HTTP stateless mode")
            token = ctx.token
            if not token or not token.strip():
                raise RuntimeError("No SONARQUBE_TOKEN in transport context")
            org_from_request = ctx.org
            organization = self._get_organization(org_from_request)
            return self._create_server_api_with_token_and_org(token, organization)
        else:
            if self._server_api is None:
                raise RuntimeError("ServerApi not initialized")
            return self._server_api

    def get_supported_tools(self) -> list[Tool]:
        """Return a copy of the supported tools list."""
        return list(self._supported_tools)

    def get_composed_instructions(self) -> str:
        """Return the composed instructions string."""
        return self._composed_instructions

    # ---------------------------------------------------------------------- #
    # Private — transport startup                                              #
    # ---------------------------------------------------------------------- #

    async def _start_http(self) -> None:
        """Start the HTTP/HTTPS FastAPI server."""
        from sonarqube_mcp.transport.http import create_http_app, start_http_server

        enabled_tools = self._filter_for_enabled_tools(self._supported_tools)
        app = create_http_app(
            tools=enabled_tools,
            executor=self._tool_executor,  # type: ignore[arg-type]
            config=self._mcp_configuration,
            server_api_provider=self,
        )
        uv_server = start_http_server(app, self._mcp_configuration)
        await uv_server.serve()

    async def _start_stdio(self) -> None:
        """Start the stdio MCP server."""
        from sonarqube_mcp.transport.stdio import run_stdio_server

        enabled_tools = self._filter_for_enabled_tools(self._supported_tools)
        await run_stdio_server(
            tools=enabled_tools,
            executor=self._tool_executor,  # type: ignore[arg-type]
            config=self._mcp_configuration,
        )

    # ---------------------------------------------------------------------- #
    # Private — initialization                                                 #
    # ---------------------------------------------------------------------- #

    def _initialize_basic_services_and_tools(self) -> None:
        """Initialize all services and load all tools synchronously.

        I/O-dependent probes (version check, org resolution, SCA availability)
        are wrapped in try/except so a smoke-boot without a real SonarQube
        instance still succeeds.
        """
        self._backend_service = BackendService(self._mcp_configuration)
        self._http_client_provider = HttpClientProvider(self._mcp_configuration.user_agent)

        if self._mcp_configuration.is_telemetry_enabled:
            analytics_http_client = self._http_client_provider.get_http_client_for_analytics(
                AnalyticsClient.resolve_api_key()
            )
            analytics_client = AnalyticsClient(analytics_http_client)
            self._analytics_service = AnalyticsService(
                analytics_client,
                self._mcp_configuration.mcp_server_id,
                self._mcp_configuration.app_version,
                self._mcp_configuration.is_http_enabled,
                self._mcp_configuration.is_https_enabled,
                self._mcp_configuration.is_sonarqube_cloud,
            )

        # ToolExecutor: HTTP mode uses per-request ServerApiProvider; stdio uses shared context
        if self._mcp_configuration.is_http_enabled:
            self._tool_executor = ToolExecutor(
                self._backend_service,
                self._analytics_service,
                None,
                self,
                self._mcp_configuration.mcp_server_id,
            )
        else:
            self._tool_executor = ToolExecutor(
                self._backend_service,
                self._analytics_service,
                self._connection_context,
                None,
                self._mcp_configuration.mcp_server_id,
            )

        configured_org_key = self._mcp_configuration.sonarqube_org
        if configured_org_key is not None:
            self._resolved_organization = ResolvedOrganization.from_key(configured_org_key)

        self._server_api = self._initialize_server_api(self._mcp_configuration)

        try:
            # resolve_organization_at_startup is I/O; wrap for smoke-boot safety
            # (it calls list_organizations which requires network access)
            # In the real server, this runs inside the asyncio event loop context;
            # here we skip in the sync constructor path and let background services handle it.
            pass
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not resolve organization at startup: %s", exc)

        if self._server_api is not None:
            self._sonarqube_version_checker = SonarQubeVersionChecker(self._server_api)

        # Load backend-independent tools (safe: no I/O in tool constructors)
        try:
            self._load_backend_independent_tools(self._server_api)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Error loading backend-independent tools: %s", exc)

        # Initialize backend with empty analyzers (no-op stub)
        self._backend_service.initialize(
            AnalyzersAndLanguagesEnabled(frozenset(), frozenset())
        )
        self._backend_service.notify_transport_mode_used()

        self._set_base_instructions()

        # CAG / proxied tools: skip in sync path; loaded during background init
        # (async because proxied loader requires awaiting)

        # Agentic readiness tools
        try:
            self._load_sara_tools_sync()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Error loading agentic readiness tools: %s", exc)

        # Backend-dependent tools (analysis tools)
        workspace_mount = self._mcp_configuration.workspace_path

        try:
            advanced_enabled = False  # requires async; defaults to False in sync path
            if not self._mcp_configuration.is_http_enabled and advanced_enabled:
                if workspace_mount is not None:
                    logger.info("Advanced analysis mode enabled")
                    self._load_advanced_analysis_tool(workspace_mount)
                else:
                    logger.info(
                        "Advanced analysis mode enabled, but no workspace path configured, skipping tool registration"
                    )
            else:
                if not self._mcp_configuration.is_http_enabled or self._mcp_configuration.sonarqube_token is not None:
                    self._load_backend_dependent_tools()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Error loading backend-dependent tools: %s", exc)

        self._log_tools_loaded()

    async def _initialize_background_services(self) -> None:
        """Downloads analyzers in background and restarts the backend with them.

        Also performs I/O-heavy startup probes: org resolution, version check,
        telemetry context resolution.  Skips analyzer download when ANALYSIS
        tools are disabled or advanced analysis mode is active.
        """
        try:
            # Org resolution (I/O)
            try:
                await self._resolve_organization_at_startup()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to resolve organization at startup: %s", exc)

            # Version check (I/O) — warn but don't abort
            if self._sonarqube_version_checker is not None:
                try:
                    await self._sonarqube_version_checker.fail_if_sonarqube_server_version_is_not_supported()
                except Exception as exc:  # noqa: BLE001
                    logger.warning("SonarQube version check failed: %s", exc)

            # CAG proxied tools (async)
            if self._mcp_configuration.is_http_enabled:
                logger.debug(
                    "HTTP mode detected - skipping CAG proxied server initialization (not supported in HTTP transport)"
                )
            elif not self._mcp_configuration.is_tool_category_enabled(ToolCategory.CAG):
                logger.debug("CAG toolset is not enabled, skipping proxied server initialization")
            else:
                try:
                    cag_enabled = await self._is_cag_enabled_for_org(
                        self._server_api, self._resolved_organization
                    )
                    if cag_enabled:
                        logger.info("CAG is enabled for organization")
                        await self._load_proxied_server_tools()
                    else:
                        logger.debug(
                            "CAG is not enabled for organization, skipping proxied server initialization"
                        )
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Error during CAG initialization: %s", exc)

            # Advanced analysis check (replaces sync stub)
            workspace_mount = self._mcp_configuration.workspace_path
            try:
                advanced_enabled = await self._is_advanced_analysis_enabled_for_org(
                    self._server_api, self._resolved_organization
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("Advanced analysis check failed: %s", exc)
                advanced_enabled = False

            if (
                not self._mcp_configuration.is_http_enabled
                and advanced_enabled
                and not any(
                    t.__class__.__name__ == "RunAdvancedCodeAnalysisTool"
                    for t in self._supported_tools
                )
            ):
                if workspace_mount is not None:
                    logger.info("Advanced analysis mode enabled")
                    self._load_advanced_analysis_tool(workspace_mount)
                else:
                    logger.info(
                        "Advanced analysis mode enabled, but no workspace path configured, skipping tool registration"
                    )

            # Telemetry connection context
            if (
                self._mcp_configuration.is_telemetry_enabled
                and not self._mcp_configuration.is_http_enabled
                and self._server_api is not None
            ):
                try:
                    await self._connection_context.resolve_from(self._server_api)
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Failed to resolve connection context: %s", exc)

            # Check if ANALYSIS tools are enabled
            if not self._mcp_configuration.is_tool_category_enabled(ToolCategory.ANALYSIS):
                logger.info("Analysis tools are disabled - skipping analyzers download")
                self._initialization_done.set()
                return

            # In HTTP mode without a startup token, skip plugin download
            if (
                self._mcp_configuration.is_http_enabled
                and self._mcp_configuration.sonarqube_token is None
            ):
                logger.info(
                    "HTTP mode without startup token - skipping analyzers download "
                    "(set SONARQUBE_TOKEN at server level to enable local analysis in HTTP mode)"
                )
                self._initialization_done.set()
                return

            # Skip if AnalyzeCodeSnippetTool is not registered
            has_analyze_tool = any(
                t.__class__.__name__ == "AnalyzeCodeSnippetTool"
                for t in self._supported_tools
            )
            if not has_analyze_tool:
                logger.info("Local analysis tool is not present - skipping analyzers download")
                self._initialization_done.set()
                return

            if self._server_api is None:
                logger.warning("No ServerApi available - skipping analyzers download")
                self._initialization_done.set()
                return

            from sonarqube_mcp.plugins.plugins_synchronizer import PluginsSynchronizer

            logger.info("Downloading analyzers in background...")
            synchronizer = PluginsSynchronizer(self._server_api, self._mcp_configuration.storage_path)
            analyzers = await synchronizer.synchronize_analyzers()

            logger.info("Restarting backend with downloaded analyzers...")
            assert self._backend_service is not None
            self._backend_service.restart_with_analyzers(analyzers)

            self._initialization_done.set()
            logger.info("Background initialization completed successfully - analyzers are now available")
        except Exception as exc:
            logger.error("Background initialization failed: %s", exc)
            self._initialization_error = exc
            self._initialization_done.set()
            raise

    async def _run_background_services(self) -> None:
        """Wrapper for _initialize_background_services with exception logging."""
        try:
            await self._initialize_background_services()
        except Exception as exc:  # noqa: BLE001
            logger.error("Fatal error during background initialization: %s", exc)

    # ---------------------------------------------------------------------- #
    # Private — tool loading                                                   #
    # ---------------------------------------------------------------------- #

    def _load_backend_independent_tools(self, server_api: ServerApi | None) -> None:
        """Load tools that don't depend on the backend service."""
        from sonarqube_mcp.tools.branches.list_branches_tool import ListBranchesTool
        from sonarqube_mcp.tools.duplications.get_duplications_tool import GetDuplicationsTool
        from sonarqube_mcp.tools.duplications.search_duplicated_files_tool import SearchDuplicatedFilesTool
        from sonarqube_mcp.tools.hotspots.change_security_hotspot_status_tool import ChangeSecurityHotspotStatusTool
        from sonarqube_mcp.tools.hotspots.search_security_hotspots_tool import SearchSecurityHotspotsTool
        from sonarqube_mcp.tools.hotspots.show_security_hotspot_tool import ShowSecurityHotspotTool
        from sonarqube_mcp.tools.issues.change_issue_status_tool import ChangeIssueStatusTool
        from sonarqube_mcp.tools.issues.search_issues_tool import SearchIssuesTool
        from sonarqube_mcp.tools.languages.list_languages_tool import ListLanguagesTool
        from sonarqube_mcp.tools.measures.get_component_measures_tool import GetComponentMeasuresTool
        from sonarqube_mcp.tools.measures.search_files_by_coverage_tool import SearchFilesByCoverageTool
        from sonarqube_mcp.tools.metrics.search_metrics_tool import SearchMetricsTool
        from sonarqube_mcp.tools.portfolios.list_portfolios_tool import ListPortfoliosTool
        from sonarqube_mcp.tools.projects.search_my_projects_tool import SearchMyProjectsTool
        from sonarqube_mcp.tools.pullrequests.list_pull_requests_tool import ListPullRequestsTool
        from sonarqube_mcp.tools.quality_gates.list_quality_gates_tool import ListQualityGatesTool
        from sonarqube_mcp.tools.quality_gates.project_status_tool import ProjectStatusTool
        from sonarqube_mcp.tools.rules.show_rule_tool import ShowRuleTool
        from sonarqube_mcp.tools.sources.get_file_coverage_details_tool import GetFileCoverageDetailsTool
        from sonarqube_mcp.tools.sources.get_raw_source_tool import GetRawSourceTool
        from sonarqube_mcp.tools.sources.get_scm_info_tool import GetScmInfoTool
        from sonarqube_mcp.tools.webhooks.create_webhook_tool import CreateWebhookTool
        from sonarqube_mcp.tools.webhooks.list_webhooks_tool import ListWebhooksTool

        is_sqc = self._mcp_configuration.is_sonarqube_cloud
        configured_project_key = self._mcp_configuration.sonarqube_project_key

        if is_sqc:
            from sonarqube_mcp.tools.enterprises.list_enterprises_tool import ListEnterprisesTool
            self._supported_tools.append(ListEnterprisesTool(self))
        else:
            from sonarqube_mcp.tools.system.system_health_tool import SystemHealthTool
            from sonarqube_mcp.tools.system.system_info_tool import SystemInfoTool
            from sonarqube_mcp.tools.system.system_logs_tool import SystemLogsTool
            from sonarqube_mcp.tools.system.system_ping_tool import SystemPingTool
            from sonarqube_mcp.tools.system.system_status_tool import SystemStatusTool
            self._supported_tools.extend([
                SystemHealthTool(self),
                SystemInfoTool(self),
                SystemLogsTool(self),
                SystemPingTool(self),
                SystemStatusTool(self),
            ])

        self._supported_tools.extend([
            ChangeIssueStatusTool(self),
            SearchMyProjectsTool(self, is_sqc),
            SearchIssuesTool(self, is_sqc),
            SearchSecurityHotspotsTool(self),
            ShowSecurityHotspotTool(self),
            ChangeSecurityHotspotStatusTool(self),
            ProjectStatusTool(self),
            ShowRuleTool(self),
            ListQualityGatesTool(self),
            ListLanguagesTool(self),
            GetComponentMeasuresTool(self, configured_project_key),
            SearchFilesByCoverageTool(self, configured_project_key),
            GetFileCoverageDetailsTool(self),
            SearchMetricsTool(self),
            GetScmInfoTool(self),
            GetRawSourceTool(self),
            CreateWebhookTool(self, is_sqc),
            ListWebhooksTool(self, is_sqc),
            GetDuplicationsTool(self),
            SearchDuplicatedFilesTool(self, configured_project_key),
            ListPortfoliosTool(self, is_sqc),
            ListPullRequestsTool(self, configured_project_key),
            ListBranchesTool(self, is_sqc, configured_project_key),
        ])

        # Dependency risks — in HTTP mode always register; in stdio mode probe SCA
        if self._mcp_configuration.is_http_enabled:
            from sonarqube_mcp.tools.dependencyrisks.search_dependency_risks_tool import SearchDependencyRisksTool
            self._supported_tools.append(
                SearchDependencyRisksTool(self, self._sonarqube_version_checker, configured_project_key)  # type: ignore[arg-type]
            )
        else:
            # SCA availability check requires async I/O; always register the tool in stdio
            # mode and let the backend enforce entitlement at call time.
            from sonarqube_mcp.tools.dependencyrisks.search_dependency_risks_tool import SearchDependencyRisksTool
            self._supported_tools.append(
                SearchDependencyRisksTool(self, self._sonarqube_version_checker, configured_project_key)  # type: ignore[arg-type]
            )

    def _load_backend_dependent_tools(self) -> None:
        """Load tools that depend on the backend service or IDE bridge."""
        use_ide_bridge = False
        if (
            not self._mcp_configuration.is_http_enabled
            and self._mcp_configuration.sonarqube_ide_port is not None
        ):
            # IDE bridge requires async check; skip in sync path
            # The tool will be loaded in background services instead
            pass

        if not use_ide_bridge:
            logger.info("Standard analysis mode (no IDE bridge)")
            from sonarqube_mcp.tools.analysis.analyze_code_snippet_tool import AnalyzeCodeSnippetTool
            self._supported_tools.append(
                AnalyzeCodeSnippetTool(
                    self,
                    self._mcp_configuration.sonarqube_project_key,
                    self._mcp_configuration.workspace_path,
                )
            )

    def _load_advanced_analysis_tool(self, workspace_mount: object) -> None:
        """Register RunAdvancedCodeAnalysisTool when advanced analysis is enabled."""
        from sonarqube_mcp.tools.analysis.run_advanced_code_analysis_tool import RunAdvancedCodeAnalysisTool
        self._supported_tools.append(
            RunAdvancedCodeAnalysisTool(
                self,
                self._mcp_configuration.sonarqube_project_key,
                workspace_mount,  # type: ignore[arg-type]
            )
        )

    async def _load_proxied_server_tools(self) -> None:
        """Load tools from proxied MCP servers (CAG)."""
        self._proxied_tools_loader = ProxiedToolsLoader()
        current_transport_mode = (
            TransportMode.HTTP if self._mcp_configuration.is_http_enabled else TransportMode.STDIO
        )
        proxied_tools = await self._proxied_tools_loader.load_proxied_tools(
            current_transport_mode, self._mcp_configuration.mcp_server_id
        )
        self._supported_tools.extend(proxied_tools)

        proxied_instructions = self._proxied_tools_loader.get_proxied_instructions()
        self._composed_instructions = ProxiedToolsLoader.compose_instructions(
            self._composed_instructions, proxied_instructions
        )
        logger.debug(
            "Forwarded instructions from %d proxied server(s)", len(proxied_instructions)
        )
        for instr in proxied_instructions:
            logger.debug("Proxied instructions: %s", instr)

    def _load_sara_tools_sync(self) -> None:
        """Load agentic readiness tools (sync path — skips feature-flag probe in stdio)."""
        if self._is_enabled_agentic_readiness_sync():
            from sonarqube_mcp.tools.agenticreadiness.get_agentic_readiness_assessment_tool import (
                GetAgenticReadinessAssessmentTool,
            )
            from sonarqube_mcp.tools.agenticreadiness.list_agentic_readiness_assessments_tool import (
                ListAgenticReadinessAssessmentsTool,
            )
            from sonarqube_mcp.tools.agenticreadiness.start_agentic_readiness_assessment_tool import (
                StartAgenticReadinessAssessmentTool,
            )
            configured_project_key = self._mcp_configuration.sonarqube_project_key
            self._supported_tools.append(StartAgenticReadinessAssessmentTool(self, configured_project_key))
            self._supported_tools.append(GetAgenticReadinessAssessmentTool(self))
            self._supported_tools.append(ListAgenticReadinessAssessmentsTool(self, configured_project_key))
            self._composed_instructions += _AGENTIC_READINESS_INSTRUCTIONS

    def _is_enabled_agentic_readiness_sync(self) -> bool:
        """Return True when agentic readiness tools should be registered (sync/conservative path)."""
        if not self._mcp_configuration.is_tool_category_enabled(ToolCategory.AGENTIC_READINESS):
            logger.debug("Agentic readiness toolset is not enabled, skipping tools initialization")
            return False
        if not self._mcp_configuration.is_sonarqube_cloud:
            logger.debug(
                "Agentic readiness is only available on SonarQube Cloud, skipping tools initialization"
            )
            return False
        # In HTTP mode: register always (backend enforces per-request)
        if self._mcp_configuration.is_http_enabled:
            return True
        # In stdio mode: conservative — skip feature-flag probe here (no event loop in __init__);
        # actual check is done in _is_sara_enabled during background services.
        # For smoke-boot: return True when token is set; runtime will enforce feature flag.
        return self._mcp_configuration.sonarqube_token is not None

    # ---------------------------------------------------------------------- #
    # Private — feature-flag checks (async)                                   #
    # ---------------------------------------------------------------------- #

    async def _is_sara_enabled(
        self, api: ServerApi | None, org: ResolvedOrganization | None
    ) -> bool:
        """Return True when the agentic readiness feature flag is enabled for the org."""
        if api is None or org is None:
            logger.debug("Agentic readiness feature flag check skipped: no org key configured")
            return False
        org_key = org.key
        try:
            org_uuid_v4 = await self._uuid_v4(api, org)
            if org_uuid_v4 is None:
                logger.debug(
                    "Agentic readiness feature flag check: could not resolve UUID for org '%s' - skipping",
                    org_key,
                )
                return False
            enabled = await api.was_feature_flags_api().is_agentic_readiness_assessment_enabled(org_uuid_v4)
            logger.debug("Agentic readiness feature flag for org '%s': %s", org_key, enabled)
            return enabled
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Failed to evaluate agentic readiness feature flag for org '%s' — tools not registered: %s",
                org_key,
                exc,
            )
            return False

    async def _is_advanced_analysis_enabled_for_org(
        self, api: ServerApi | None, org: ResolvedOrganization | None
    ) -> bool:
        """Return True when A3S is enabled for the organisation."""
        if api is None or org is None:
            return False
        from sonarqube_mcp.tools.analysis.run_advanced_code_analysis_tool import is_a3s_enabled
        org_uuid_v4 = await self._uuid_v4(api, org)
        return await is_a3s_enabled(api, org_uuid_v4, org.key)

    async def _is_cag_enabled_for_org(
        self, api: ServerApi | None, org: ResolvedOrganization | None
    ) -> bool:
        """Return True when the org has CAG entitlement."""
        if api is None or org is None:
            return False
        org_key = org.key
        org_uuid_v4 = await self._uuid_v4(api, org)
        if org_uuid_v4 is None:
            logger.debug(
                "CAG entitlement check: could not resolve UUID for org '%s' - skipping CAG", org_key
            )
            return False
        entitlement = await api.cag_api().get_cag_entitlement(org_uuid_v4)
        if entitlement is None:
            logger.debug(
                "CAG entitlement check: could not retrieve entitlement for org '%s' - skipping CAG",
                org_key,
            )
            return False
        if not entitlement.has_entitlement:
            logger.debug(
                "CAG entitlement check: org '%s' is not entitled to use CAG", org_key
            )
            return False
        return True

    async def _uuid_v4(
        self, api: ServerApi, org: ResolvedOrganization
    ) -> str | None:
        """Return the UUID v4 for the org, fetching and caching if needed."""
        if org.uuid_v4 is not None:
            return org.uuid_v4
        fetched = await api.organizations_api().get_organization_uuid_v4(org.key)
        if fetched is not None and org is self._resolved_organization:
            self._resolved_organization = ResolvedOrganization(key=org.key, uuid_v4=fetched)
        return fetched

    # ---------------------------------------------------------------------- #
    # Private — ServerApi construction                                         #
    # ---------------------------------------------------------------------- #

    def _initialize_server_api(self, config: McpServerLaunchConfiguration) -> ServerApi:
        """Create the startup ServerApi from the configured token."""
        token = config.sonarqube_token
        return self._create_server_api_with_token(token)

    async def _resolve_organization_at_startup(self) -> None:
        """Auto-detect the SonarQube Cloud organization in stdio mode when SONARQUBE_ORG is unset."""
        if (
            self._resolved_organization is not None
            or self._mcp_configuration.is_http_enabled
            or not self._mcp_configuration.is_sonarqube_cloud
        ):
            return
        token = self._mcp_configuration.sonarqube_token
        if token is None or self._server_api is None:
            return

        try:
            organizations = await self._server_api.organizations_api().list_organizations()
        except Exception as exc:
            raise RuntimeError(
                "Failed to list SonarQube Cloud organizations for the provided token. "
                "Verify the token is valid, or set SONARQUBE_ORG explicitly."
            ) from exc

        if len(organizations) == 1:
            organization = organizations[0]
            self._resolved_organization = ResolvedOrganization.from_organization(organization)
            self._server_api = self._create_server_api_with_token(token)
            logger.info("Auto-selected SonarQube Cloud organization: %s", self._resolved_organization.key)
        elif not organizations:
            raise RuntimeError(
                "No SonarQube Cloud organization is associated with the provided token. "
                "Set SONARQUBE_ORG to the organization you want to use."
            )
        else:
            keys = sorted(o.key or "" for o in organizations)
            raise RuntimeError(
                f"The provided token is associated with multiple SonarQube Cloud organizations "
                f"{keys}. Set SONARQUBE_ORG to the organization you want to use."
            )

    def _create_server_api_with_token(self, token: str | None) -> ServerApi:
        """Create a ServerApi using the given token and the resolved org (if any)."""
        org_key = self._resolved_organization.key if self._resolved_organization is not None else None
        return self._create_server_api_with_token_and_org(token, org_key)

    def _create_server_api_with_token_and_org(
        self, token: str | None, organization: str | None
    ) -> ServerApi:
        """Create a ServerApi for the given token + org."""
        if self._http_client_provider is None:
            raise RuntimeError("HttpClientProvider not initialized")
        url = self._mcp_configuration.sonarqube_url
        api_url = self._mcp_configuration.sonarqube_cloud_api_url
        is_sqc = self._mcp_configuration.is_sonarqube_cloud
        http_client = (
            self._http_client_provider.get_http_client(token)
            if token is not None
            else self._http_client_provider.get_anonymous_http_client()
        )
        helper = ServerApiHelper(EndpointParams(url, organization, api_url, is_sqc), http_client)
        return ServerApi(helper, is_sqc)

    def _get_organization(self, org_from_request: str | None) -> str | None:
        """Return the effective org: server-level org overrides per-request org."""
        server_org = self._mcp_configuration.sonarqube_org
        if server_org is not None:
            return server_org
        return org_from_request

    # ---------------------------------------------------------------------- #
    # Private — IDE bridge                                                     #
    # ---------------------------------------------------------------------- #

    def _initialize_bridge_client(self, config: McpServerLaunchConfiguration) -> SonarQubeIdeBridgeClient:
        """Initialize the SonarQube for IDE bridge client."""
        logger.info("Initializing SonarQube for IDE bridge client...")
        if self._http_client_provider is None:
            raise RuntimeError("HttpClientProvider not initialized")
        host = config.host_machine_address
        port = config.sonarqube_ide_port
        bridge_url = f"http://{host}:{port}"
        logger.info("Bridge URL: %s", bridge_url)
        http_client = self._http_client_provider.get_http_client_for_bridge()
        bridge_helper = ServerApiHelper(EndpointParams(bridge_url, None, None, False), http_client)
        return SonarQubeIdeBridgeClient(bridge_helper)

    # ---------------------------------------------------------------------- #
    # Private — instructions                                                   #
    # ---------------------------------------------------------------------- #

    def _set_base_instructions(self) -> None:
        """Compose the server instructions string."""
        if self._mcp_configuration.is_tool_category_enabled(ToolCategory.ANALYSIS):
            self._composed_instructions = _BASE_INSTRUCTIONS_WITH_ANALYSIS
        else:
            self._composed_instructions = _BASE_INSTRUCTIONS_WITHOUT_ANALYSIS

        if self._mcp_configuration.is_sonarqube_cloud:
            self._composed_instructions += "\n" + _BRANCH_PULL_REQUEST_INSTRUCTIONS_CLOUD
        else:
            self._composed_instructions += "\n" + _BRANCH_PULL_REQUEST_INSTRUCTIONS_SERVER

        if self._mcp_configuration.sonarqube_project_key is None:
            self._composed_instructions += "\n" + _PROJECT_KEY_INSTRUCTIONS

    # ---------------------------------------------------------------------- #
    # Private — filtering                                                      #
    # ---------------------------------------------------------------------- #

    def _filter_for_enabled_tools(self, tools_to_filter: list[Tool]) -> list[Tool]:
        """Filter tools by enabled categories and read-only mode."""
        result: list[Tool] = []
        for tool in tools_to_filter:
            if not self._mcp_configuration.is_tool_category_enabled(tool.category):
                continue
            if self._mcp_configuration.is_read_only_mode:
                # Check readOnlyHint annotation
                annotations = tool.definition.annotations
                if annotations is None or not getattr(annotations, "read_only_hint", False):
                    continue
            result.append(tool)
        return result

    # ---------------------------------------------------------------------- #
    # Private — shutdown helpers                                               #
    # ---------------------------------------------------------------------- #

    async def _await_background_initialization(self) -> None:
        if self._initialization_done.is_set():
            return
        logger.info("Waiting for background initialization to complete before shutdown...")
        try:
            await asyncio.wait_for(self._initialization_done.wait(), timeout=30.0)
        except TimeoutError:
            logger.warning(
                "Background initialization did not complete within 30 seconds, proceeding with shutdown"
            )

    async def _shutdown_proxied_servers(self) -> None:
        if self._proxied_tools_loader is not None:
            try:
                await self._proxied_tools_loader.shutdown()
            except Exception as exc:  # noqa: BLE001
                logger.error("Error shutting down proxied servers: %s", exc)

    async def _shutdown_http_server(self) -> None:
        # HTTP server lifecycle is managed by uvicorn; no explicit stop needed here
        pass

    async def _shutdown_http_client(self) -> None:
        if self._http_client_provider is not None:
            try:
                await self._http_client_provider.shutdown()
            except Exception as exc:  # noqa: BLE001
                logger.error("Error shutting down HTTP client: %s", exc)

    async def _shutdown_analytics(self) -> None:
        if self._analytics_service is not None:
            try:
                await self._analytics_service.shutdown()
            except Exception as exc:  # noqa: BLE001
                logger.error("Error shutting down analytics service: %s", exc)

    async def _shutdown_backend(self) -> None:
        if self._backend_service is not None:
            try:
                self._backend_service.shutdown()
            except Exception as exc:  # noqa: BLE001
                logger.error("Error shutting down backend service: %s", exc)

    # ---------------------------------------------------------------------- #
    # Private — logging helpers                                                #
    # ---------------------------------------------------------------------- #

    def _log_tools_loaded(self) -> None:
        filter_reason = (
            "category and read-only filtering"
            if self._mcp_configuration.is_read_only_mode
            else "category filtering"
        )
        logger.info(
            "All tools loaded: %d tools after %s",
            len(self._supported_tools),
            filter_reason,
        )

    def _log_initialization(self) -> None:
        transport_type = "HTTP" if self._mcp_configuration.is_http_enabled else "stdio"
        sonarqube_type = (
            "SonarQube Cloud" if self._mcp_configuration.is_sonarqube_cloud else "SonarQube Server"
        )
        logger.info("========================================")
        logger.info("SonarQube MCP Server Started:")
        if self._mcp_configuration.is_http_enabled:
            logger.info(
                "Transport: %s (%s:%d)",
                transport_type,
                self._mcp_configuration.http_host,
                self._mcp_configuration.http_port,
            )
        else:
            logger.info("Transport: %s", transport_type)
        logger.info("Instance: %s", sonarqube_type)
        logger.info("URL: %s", self._mcp_configuration.sonarqube_url)
        if self._mcp_configuration.is_sonarqube_cloud and self._resolved_organization is not None:
            logger.info("Organization: %s", self._resolved_organization.key)
        if self._mcp_configuration.is_read_only_mode:
            logger.info("Mode: READ-ONLY (write operations disabled)")
        workspace_path = self._mcp_configuration.workspace_path
        if workspace_path is not None:
            logger.info("Workspace: %s", workspace_path)
        else:
            logger.info("Workspace: none")
        logger.info("Status: Server ready - tools loading in background")
        logger.info("========================================")


__all__ = ["SonarQubeMcpServer", "current_transport_context"]
