"""Read what a Terraform plan will do to each resource."""

from __future__ import annotations

from dataclasses import dataclass

from ariadne.ingest.terraform import change_uri


@dataclass(frozen=True)
class PlannedChange:
    address: str
    uri: str
    action: str  # create, update, delete or replace


def classify(actions: list[str]) -> str | None:
    """Collapse Terraform's action list; None means nothing changes."""
    kinds = set(actions)
    if {"create", "delete"} <= kinds:
        return "replace"
    for action in ("create", "update", "delete"):
        if action in kinds:
            return action
    return None


def planned_changes(plan: dict) -> list[PlannedChange]:
    changes = []
    for change in plan.get("resource_changes", []):
        if change.get("mode", "managed") != "managed":
            continue
        action = classify((change.get("change") or {}).get("actions", []))
        if action is not None:
            changes.append(PlannedChange(change.get("address", ""), change_uri(change), action))
    return sorted(changes, key=lambda c: c.uri)
