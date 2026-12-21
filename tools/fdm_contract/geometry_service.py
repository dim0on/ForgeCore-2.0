"""Provider-neutral geometry service interface and deterministic test double.

The scripted provider is test-only. It returns fixture-authored reports and does not
inspect geometry payloads or establish production geometric truth.
"""
from dataclasses import dataclass
from typing import Any, Mapping, Protocol


@dataclass(frozen=True)
class ResourceReference:
    resource_id: str
    revision: str
    content_fingerprint: str


@dataclass(frozen=True)
class ServiceResult:
    outcome: str
    provider_id: str
    provider_version: str
    value: Any = None
    diagnostics: tuple = ()


class GeometryService(Protocol):
    def resolve_planar_region(self, reference: ResourceReference) -> ServiceResult:
        """Resolve exactly one immutable planar-region revision."""
        ...

    def validate_planar_region(self, descriptor: Mapping[str, Any], planarity_tolerance: Mapping[str, Any]) -> ServiceResult:
        """Evaluate topology and planarity against an explicit tolerance."""
        ...

    def assess_error_bound(self, descriptor: Mapping[str, Any], decision_margin: Mapping[str, Any]) -> ServiceResult:
        """Assess whether declared approximation error fits a decision margin."""
        ...


class ScriptedGeometryService:
    """Deterministic fixture-backed test double; never a production provider."""

    provider_id = "forgecore.geometry.test-double"
    provider_version = "1.0"
    production_capable = False

    def __init__(self, descriptors=None, validation_reports=None, error_assessments=None):
        self._descriptors = descriptors or {}
        self._validation_reports = validation_reports or {}
        self._error_assessments = error_assessments or {}

    @staticmethod
    def _key(resource_id, revision):
        return (resource_id, revision)

    def resolve_planar_region(self, reference):
        descriptor = self._descriptors.get(self._key(reference.resource_id, reference.revision))
        if descriptor is None:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_RESOURCE_NOT_RESOLVED",))
        payload = descriptor.get("representation", {}).get("payload", {})
        if payload.get("content_fingerprint") != reference.content_fingerprint:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_RESOURCE_FINGERPRINT_MISMATCH",))
        if descriptor.get("geometry_kind") != "planar-region":
            return ServiceResult("unsupported", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_RESOURCE_KIND_UNSUPPORTED",))
        quality = descriptor.get("quality", {}).get("state")
        outcome = "success_exact" if quality == "exact" else (
            "success_approximate" if quality == "bounded-approximation" else "unsupported"
        )
        return ServiceResult(outcome, self.provider_id, self.provider_version, descriptor)

    def validate_planar_region(self, descriptor, planarity_tolerance):
        key = self._key(descriptor.get("geometry_id"), descriptor.get("revision_id"))
        report = self._validation_reports.get(key)
        if report is None:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_VALIDATION_EVIDENCE_MISSING",))
        if report.get("checked_tolerance") != planarity_tolerance:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_VALIDATION_TOLERANCE_MISMATCH",))
        state = report.get("state")
        outcome = "success_exact" if state == "valid" else (
            "invalid_input" if state == "invalid" else "indeterminate"
        )
        return ServiceResult(outcome, self.provider_id, self.provider_version, report)

    def assess_error_bound(self, descriptor, decision_margin):
        key = self._key(descriptor.get("geometry_id"), descriptor.get("revision_id"))
        assessment = self._error_assessments.get(key)
        if assessment is None:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_ERROR_BOUND_EVIDENCE_MISSING",))
        if assessment.get("decision_margin") != decision_margin:
            return ServiceResult("indeterminate", self.provider_id, self.provider_version,
                                 diagnostics=("CGM_DECISION_MARGIN_MISMATCH",))
        state = assessment.get("state")
        outcome = "success_exact" if state == "within-margin" else (
            "invalid_input" if state == "exceeds-margin" else "indeterminate"
        )
        return ServiceResult(outcome, self.provider_id, self.provider_version, assessment)
