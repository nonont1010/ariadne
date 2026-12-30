from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone

from ariadne.ingest.plugin import EdgeScope, IngestResult
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.uri import mint_uri

_ROLE_ARN_RE = re.compile(
    r"^arn:aws:iam::(?P<account>\d{12}):role/(?P<role>.+)$"
)


def _parse_role_arn(role_arn: str) -> tuple[str, str]:
    match = _ROLE_ARN_RE.match(role_arn)
    if match is None:
        raise ValueError(f"unsupported IAM role ARN: {role_arn!r}")
    return match.group("account"), match.group("role")


class CodePipelineParser:
    name = "codepipeline"
    version = "0.1.0"

    def parse(self, raw: bytes | str, *, source_artifact: str) -> IngestResult:
        if isinstance(raw, bytes):
            text = raw.decode("utf-8")
        else:
            text = raw
        doc = json.loads(text)
        pipeline_def = doc.get("pipeline") or {}
        now = datetime.now(timezone.utc)
        prov = Provenance(
            source_artifact=source_artifact,
            parser_version=self.version,
            ingested_at=now,
            confidence_score=1.0,
        )

        pipeline_name = pipeline_def.get("name") or "unknown"
        role_arn = pipeline_def.get("roleArn") or ""
        account_id, role_name = _parse_role_arn(role_arn) if role_arn else ("unknown", "unknown")

        principal_uri = mint_uri("aws", account_id, "iam-role", role_name)
        principal_id = principal_uri

        pipeline_uri = mint_uri("codepipeline", account_id, pipeline_name)
        pipeline_id = pipeline_uri
        stages_data = pipeline_def.get("stages") or []

        action_summaries: list[dict] = []
        for stage in stages_data:
            for action in stage.get("actions") or []:
                cfg = action.get("configuration") or {}
                action_summaries.append(
                    {
                        "stage": stage.get("name"),
                        "action": action.get("name"),
                        "project_name": cfg.get("ProjectName"),
                        "branch_name": cfg.get("BranchName"),
                    }
                )

        pipeline = GraphNode(
            id=pipeline_id,
            label=NodeLabel.PIPELINE,
            canonical_uri=pipeline_uri,
            properties={
                "name": pipeline_name,
                "execution_role_arn": role_arn,
                "role_principal_id": principal_id,
                "actions": action_summaries,
            },
            provenance=prov,
            valid_from=now,
            valid_to=None,
        )

        principal = GraphNode(
            id=principal_id,
            label=NodeLabel.IAM_PRINCIPAL,
            canonical_uri=principal_uri,
            properties={"arn": role_arn, "role_name": role_name},
            provenance=prov,
            valid_from=now,
            valid_to=None,
        )

        nodes: list[GraphNode] = [pipeline, principal]
        edges: list[GraphEdge] = []

        if role_arn:
            edges.append(
                GraphEdge(
                    id=str(
                        uuid.uuid5(uuid.NAMESPACE_URL, f"{pipeline_id}:{principal_id}:assumes")
                    ),
                    type=EdgeType.ASSUMES_ROLE,
                    source_id=pipeline_id,
                    target_id=principal_id,
                    properties={},
                    provenance=prov,
                )
            )

        for stage in stages_data:
            stage_name = stage.get("name") or "unknown"
            stage_uri = mint_uri("codepipeline", account_id, pipeline_name, stage_name)
            stage_id = stage_uri
            stage_node = GraphNode(
                id=stage_id,
                label=NodeLabel.PIPELINE_STAGE,
                canonical_uri=stage_uri,
                properties={"name": stage_name, "pipeline_name": pipeline_name},
                provenance=prov,
                valid_from=now,
                valid_to=None,
            )
            nodes.append(stage_node)
            edges.append(
                GraphEdge(
                    id=str(
                        uuid.uuid5(uuid.NAMESPACE_URL, f"{pipeline_id}:{stage_id}:contains")
                    ),
                    type=EdgeType.CONTAINS,
                    source_id=pipeline_id,
                    target_id=stage_id,
                    properties={},
                    provenance=prov,
                )
            )

        # A definition is always the whole pipeline.
        source = frozenset({pipeline_id})
        scopes = [
            EdgeScope(EdgeType.CONTAINS, sources=source, owns_targets=True),
            EdgeScope(EdgeType.ASSUMES_ROLE, sources=source),
        ]
        return IngestResult(nodes=nodes, edges=edges, scopes=scopes)
