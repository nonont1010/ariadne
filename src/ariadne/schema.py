from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator

from ariadne.provenance import Provenance
from ariadne.uri import ECASKP_CANONICAL_URI_PATTERN


class NodeLabel(StrEnum):
    REPOSITORY = "Repository"
    COMMIT = "Commit"
    ARTIFACT = "Artifact"
    PIPELINE = "Pipeline"
    PIPELINE_STAGE = "PipelineStage"
    IAC_MODULE = "IaCModule"
    CLOUD_RESOURCE = "CloudResource"
    NETWORK_BOUNDARY = "NetworkBoundary"
    IAM_PRINCIPAL = "IAMPrincipal"
    IAM_POLICY = "IAMPolicy"
    CONFIG_SNAPSHOT = "ConfigSnapshot"
    LOGICAL_SERVICE = "LogicalService"


class EdgeType(StrEnum):
    CONTAINS = "CONTAINS"
    TRIGGERS = "TRIGGERS"
    DEPLOYS = "DEPLOYS"
    PROVISIONS = "PROVISIONS"
    ROUTES_TO = "ROUTES_TO"
    READS_FROM = "READS_FROM"
    WRITES_TO = "WRITES_TO"
    ASSUMES_ROLE = "ASSUMES_ROLE"
    BOUND_TO = "BOUND_TO"
    ALLOWS_INGRESS = "ALLOWS_INGRESS"
    ALLOWS_EGRESS = "ALLOWS_EGRESS"
    DRIFTED_FROM = "DRIFTED_FROM"
    DEPENDS_ON = "DEPENDS_ON"


class GraphNode(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    label: NodeLabel
    canonical_uri: str
    properties: dict
    provenance: Provenance
    valid_from: datetime
    valid_to: datetime | None

    @field_validator("canonical_uri")
    @classmethod
    def validate_canonical_uri(cls, value: str) -> str:
        if not ECASKP_CANONICAL_URI_PATTERN.match(value):
            raise ValueError(
                "canonical_uri must match urn:ecaskp:<kind>:<opaque> "
                "(non-empty kind and at least one opaque segment)"
            )
        return value


class GraphEdge(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    type: EdgeType
    source_id: str
    target_id: str
    properties: dict
    provenance: Provenance