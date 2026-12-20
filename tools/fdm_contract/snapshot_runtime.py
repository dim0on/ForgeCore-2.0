"""Exact-revision FDM resource resolver contract and scripted test double."""
from typing import Protocol
from geometry_service import ResourceReference, ServiceResult


class FDMPartProfileResolver(Protocol):
    def resolve_part_profile(self, reference: ResourceReference) -> ServiceResult:
        """Resolve the exact Part Definition profile resource revision and fingerprint."""
        ...


class ScriptedPartProfileResolver:
    """Fixture-backed non-production resolver; does not read a persistent FDM store."""
    provider_id = "forgecore.fdm.test-double"
    provider_version = "1.0"
    production_capable = False

    def __init__(self, resources=None):
        self._resources = resources or {}

    def resolve_part_profile(self, reference: ResourceReference) -> ServiceResult:
        item = self._resources.get((reference.resource_id, reference.revision))
        if item is None:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version, diagnostics=("FDM_PROFILE_RESOURCE_NOT_RESOLVED",))
        fingerprint, profile = item
        if fingerprint != reference.content_fingerprint:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version, diagnostics=("FDM_PROFILE_FINGERPRINT_MISMATCH",))
        return ServiceResult("success_exact", self.provider_id, self.provider_version, profile)
