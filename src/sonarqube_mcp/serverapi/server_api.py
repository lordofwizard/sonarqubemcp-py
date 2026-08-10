# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ServerApi — facade that wires all 25 Server API clients together.

Ported from:
  serverapi/ServerApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.a3s import A3sAnalysisApi
from sonarqube_mcp.serverapi.agenticreadiness import AgenticReadinessApi, WasFeatureFlagsApi
from sonarqube_mcp.serverapi.branches import ProjectBranchesApi
from sonarqube_mcp.serverapi.cag import CagApi
from sonarqube_mcp.serverapi.components import ComponentsApi
from sonarqube_mcp.serverapi.duplications import DuplicationsApi
from sonarqube_mcp.serverapi.enterprises import EnterprisesApi
from sonarqube_mcp.serverapi.features import FeaturesApi
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.hotspots import HotspotsApi
from sonarqube_mcp.serverapi.issues import IssuesApi
from sonarqube_mcp.serverapi.languages import LanguagesApi
from sonarqube_mcp.serverapi.measures import MeasuresApi
from sonarqube_mcp.serverapi.metrics import MetricsApi
from sonarqube_mcp.serverapi.organizations import OrganizationsApi
from sonarqube_mcp.serverapi.plugins import PluginsApi
from sonarqube_mcp.serverapi.pullrequests import PullRequestsApi
from sonarqube_mcp.serverapi.quality_gates import QualityGatesApi
from sonarqube_mcp.serverapi.quality_profiles import QualityProfilesApi
from sonarqube_mcp.serverapi.rules import RulesApi
from sonarqube_mcp.serverapi.sca import ScaApi
from sonarqube_mcp.serverapi.sources import SourcesApi
from sonarqube_mcp.serverapi.system import SystemApi
from sonarqube_mcp.serverapi.users import UsersApi
from sonarqube_mcp.serverapi.views import ViewsApi
from sonarqube_mcp.serverapi.webhooks import WebhooksApi


class ServerApi:
    """Facade that creates and returns each domain-specific API client.

    Each factory method is a plain synchronous call that constructs and
    returns a new API instance wrapping the shared ``ServerApiHelper``.
    """

    def __init__(self, helper: ServerApiHelper, is_sonarqube_cloud: bool) -> None:
        self._helper = helper
        self._is_sonarqube_cloud = is_sonarqube_cloud

    # ------------------------------------------------------------------ #
    # Quality                                                              #
    # ------------------------------------------------------------------ #

    def quality_gates_api(self) -> QualityGatesApi:
        return QualityGatesApi(self._helper)

    def quality_profiles_api(self) -> QualityProfilesApi:
        return QualityProfilesApi(self._helper)

    def measures_api(self) -> MeasuresApi:
        return MeasuresApi(self._helper)

    def metrics_api(self) -> MetricsApi:
        return MetricsApi(self._helper)

    def duplications_api(self) -> DuplicationsApi:
        return DuplicationsApi(self._helper)

    def sources_api(self) -> SourcesApi:
        return SourcesApi(self._helper)

    def languages_api(self) -> LanguagesApi:
        return LanguagesApi(self._helper)

    # ------------------------------------------------------------------ #
    # Core                                                                 #
    # ------------------------------------------------------------------ #

    def issues_api(self) -> IssuesApi:
        return IssuesApi(self._helper)

    def hotspots_api(self) -> HotspotsApi:
        return HotspotsApi(self._helper)

    def rules_api(self) -> RulesApi:
        return RulesApi(self._helper)

    # ------------------------------------------------------------------ #
    # Projects & structure                                                 #
    # ------------------------------------------------------------------ #

    def components_api(self) -> ComponentsApi:
        return ComponentsApi(self._helper)

    def pull_requests_api(self) -> PullRequestsApi:
        return PullRequestsApi(self._helper)

    def project_branches_api(self) -> ProjectBranchesApi:
        return ProjectBranchesApi(self._helper)

    def organizations_api(self) -> OrganizationsApi:
        return OrganizationsApi(self._helper)

    def users_api(self) -> UsersApi:
        return UsersApi(self._helper)

    def features_api(self) -> FeaturesApi:
        return FeaturesApi(self._helper)

    # ------------------------------------------------------------------ #
    # Ops                                                                  #
    # ------------------------------------------------------------------ #

    def system_api(self) -> SystemApi:
        return SystemApi(self._helper)

    def plugins_api(self) -> PluginsApi:
        # PluginsApi requires (helper, is_sonarqube_cloud) — two args, matching Java.
        return PluginsApi(self._helper, self._is_sonarqube_cloud)

    def webhooks_api(self) -> WebhooksApi:
        return WebhooksApi(self._helper)

    def views_api(self) -> ViewsApi:
        return ViewsApi(self._helper)

    def enterprises_api(self) -> EnterprisesApi:
        return EnterprisesApi(self._helper)

    # ------------------------------------------------------------------ #
    # Advanced                                                             #
    # ------------------------------------------------------------------ #

    def sca_api(self) -> ScaApi:
        return ScaApi(self._helper)

    def cag_api(self) -> CagApi:
        return CagApi(self._helper)

    def a3s_analysis_api(self) -> A3sAnalysisApi:
        return A3sAnalysisApi(self._helper)

    def agentic_readiness_api(self) -> AgenticReadinessApi:
        return AgenticReadinessApi(self._helper)

    def was_feature_flags_api(self) -> WasFeatureFlagsApi:
        return WasFeatureFlagsApi(self._helper)

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def get_organization(self) -> str | None:
        """Delegate to helper; returns ``None`` when no organization is set."""
        return self._helper.organization

    def is_sonarqube_cloud(self) -> bool:
        """Return ``True`` when targeting SonarQube Cloud."""
        return self._is_sonarqube_cloud
