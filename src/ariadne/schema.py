from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel

from ariadne.provenance import Provenance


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


class GraphNode(BaseModel):
    id: str
    label: NodeLabel
    canonical_uri: str
    properties: dict
    provenance: Provenance
    valid_from: datetime
    valid_to: datetime | None


class GraphEdge(BaseModel):
    id: str
    type: EdgeType
    source_id: str
    target_id: str
    properties: dict
    provenance: Provenance