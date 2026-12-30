from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

from ariadne.ingest.plugin import EdgeScope, IngestResult
from ariadne.ingest.terraform_refs import resolve_dependencies, strip_indexes
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.uri import mint_uri

_TERRAFORM_TO_CF: dict[str, str] = {
    "aws_s3_bucket": "AWS::S3::Bucket",
    "aws_iam_role": "AWS::IAM::Role",
    "aws_security_group": "AWS::EC2::SecurityGroup",
}


def _account_from_after(after: dict) -> str:
    tags = after.get("tags")
    if isinstance(tags, dict):
        account = tags.get("AccountId")
        if isinstance(account, str) and account:
            return account
    return "unknown"


def _module_key(module_address: str) -> str:
    return module_address if module_address else "root"


def _resource_address(change: dict) -> str:
    address = change.get("address")
    if isinstance(address, str) and address:
        return address
    mod = _module_key(change.get("module_address") or "")
    resource_type = change.get("type") or "unknown"
    name = change.get("name") or "unknown"
    index = change.get("index")
    base = f"{mod}.{resource_type}.{name}"
    if index is not None:
        return f"{base}[{index}]"
    return base


def change_uri(change: dict) -> str:
    """Canonical URI of the resource a plan entry describes (also for deletes)."""
    body = change.get("change") or {}
    state = body.get("after")
    if state is None:
        state = body.get("before") or {}
    return mint_uri(
        "aws",
        _account_from_after(state),
        change.get("type") or "unknown",
        _resource_address(change),
    )


def _removed_uris(change: dict) -> list[str]:
    """URIs that no longer exist once this plan entry is applied."""
    if change.get("deposed"):
        return []  # an old copy goes away; the resource at this address stays
    body = change.get("change") or {}
    uris = []
    if body.get("actions") == ["delete"]:
        uris.append(change_uri(change))
    previous = change.get("previous_address")
    if previous:  # moved block
        before = {"after": body.get("before") or body.get("after")}
        uris.append(change_uri({**change, "address": previous, "change": before}))
    return uris


def _source_artifact_uri_segment(source_artifact: str) -> str:
    digest = hashlib.sha256(source_artifact.encode("utf-8")).hexdigest()
    return digest[:16]


class TerraformPlanParser:
    name = "terraform-plan"
    version = "0.1.0"

    def parse(self, raw: bytes | str, *, source_artifact: str) -> IngestResult:
        if isinstance(raw, bytes):
            text = raw.decode("utf-8")
        else:
            text = raw
        plan = json.loads(text)
        now = datetime.now(timezone.utc)
        prov = Provenance(
            source_artifact=source_artifact,
            parser_version=self.version,
            ingested_at=now,
            confidence_score=1.0,
        )

        nodes: list[GraphNode] = []
        edges: list[GraphEdge] = []
        modules: dict[str, GraphNode] = {}
        instances: dict[str, list[str]] = {}  # config address -> node ids
        removed: set[str] = set()

        for change in plan.get("resource_changes", []):
            if change.get("mode", "managed") != "managed":
                continue
            removed.update(_removed_uris(change))
            resource_type = change.get("type")
            name = change.get("name")
            change_body = change.get("change") or {}
            after = change_body.get("after")
            if not resource_type or not name or after is None:
                continue

            mod_key = _module_key(change.get("module_address") or "")
            if mod_key not in modules:
                artifact_seg = _source_artifact_uri_segment(source_artifact)
                module_uri = mint_uri("iac", "terraform", mod_key, artifact_seg)
                module_id = module_uri
                modules[mod_key] = GraphNode(
                    id=module_id,
                    label=NodeLabel.IAC_MODULE,
                    canonical_uri=module_uri,
                    properties={
                        "module_address": change.get("module_address") or "",
                        "source_artifact": source_artifact,
                    },
                    provenance=prov,
                    valid_from=now,
                    valid_to=None,
                )
                nodes.append(modules[mod_key])

            account_id = _account_from_after(after)
            cf_type = _TERRAFORM_TO_CF.get(resource_type, resource_type)
            address_key = _resource_address(change)
            resource_uri = mint_uri("aws", account_id, resource_type, address_key)
            resource_id = resource_uri
            resource = GraphNode(
                id=resource_id,
                label=NodeLabel.CLOUD_RESOURCE,
                canonical_uri=resource_uri,
                properties={
                    "resource_type": cf_type,
                    "terraform_type": resource_type,
                    "terraform_name": name,
                    "address": change.get("address", ""),
                    **{
                        k: v
                        for k, v in after.items()
                        if k in ("bucket", "name", "tags")
                    },
                },
                provenance=prov,
                valid_from=now,
                valid_to=None,
            )
            nodes.append(resource)
            instances.setdefault(strip_indexes(address_key), []).append(resource_id)

            module = modules[mod_key]
            edges.append(
                GraphEdge(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{module.id}:{resource.id}")),
                    type=EdgeType.PROVISIONS,
                    source_id=module.id,
                    target_id=resource.id,
                    properties={},
                    provenance=prov,
                )
            )

        pairs, unresolved = resolve_dependencies(
            plan.get("configuration") or {}, set(instances)
        )
        for dependent, dependency in sorted(pairs):
            targets = instances[dependency]
            # With several instances the plan does not say which one is used.
            confidence = 1.0 if len(targets) == 1 else 0.8
            edge_prov = prov.model_copy(update={"confidence_score": confidence})
            for source_id in instances[dependent]:
                for target_id in targets:
                    key = f"{source_id}:{target_id}:depends_on"
                    edges.append(
                        GraphEdge(
                            id=str(uuid.uuid5(uuid.NAMESPACE_URL, key)),
                            type=EdgeType.DEPENDS_ON,
                            source_id=source_id,
                            target_id=target_id,
                            properties={},
                            provenance=edge_prov,
                        )
                    )

        scopes = []
        if plan.get("configuration"):
            # Only between resources in this plan: a -target plan leaves others out.
            planned = frozenset(node_id for ids in instances.values() for node_id in ids)
            scopes.append(EdgeScope(EdgeType.DEPENDS_ON, sources=planned, targets=planned))

        return IngestResult(
            nodes=nodes,
            edges=edges,
            unresolved=sorted(unresolved),
            removed=sorted(removed),
            scopes=scopes,
        )
