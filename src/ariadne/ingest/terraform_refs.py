"""Resolve resource-to-resource dependencies from a Terraform plan's `configuration`."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

_INDEX = re.compile(r'\[(?:"(?:[^"\\]|\\.)*"|\d+)\]')
# Refer to the block itself, not to another resource.
_IGNORED_ROOTS = frozenset({"count", "each", "path", "self", "terraform"})


def strip_indexes(address: str) -> str:
    return _INDEX.sub("", address)


@dataclass(frozen=True)
class _Scope:
    config: dict
    prefix: str  # "" or "module.a."
    parent: _Scope | None = None
    inputs: dict | None = None  # expressions of the module call


def _references(value: object) -> Iterator[str]:
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "references":
                yield from child
            else:
                yield from _references(child)
    elif isinstance(value, list):
        for child in value:
            yield from _references(child)


def _most_specific(refs: list[str]) -> list[str]:
    """Terraform lists `a.b.attr` and also `a.b`; keep only the longest form."""
    clean = sorted({strip_indexes(r) for r in refs})
    return [r for r in clean if not any(o.startswith(r + ".") for o in clean)]


def _child(scope: _Scope, name: str) -> _Scope | None:
    call = scope.config.get("module_calls", {}).get(name)
    if call is None:
        return None
    return _Scope(
        config=call.get("module", {}),
        prefix=f"{scope.prefix}module.{name}.",
        parent=scope,
        inputs=call.get("expressions", {}),
    )


def _resolve_all(
    refs: list[str], scope: _Scope, known: set[str], unresolved: set[str]
) -> set[str]:
    found: set[str] = set()
    for ref in _most_specific(refs):
        parts = ref.split(".")
        root = parts[0]
        if root in _IGNORED_ROOTS:
            continue
        if root == "var" and len(parts) > 1:
            # A root variable has no parent, and so no resource behind it.
            if scope.parent is not None:
                expression = (scope.inputs or {}).get(parts[1], {})
                found |= _resolve_all(
                    list(_references(expression)), scope.parent, known, unresolved
                )
            continue
        if root == "module" and len(parts) > 1:
            child = _child(scope, parts[1])
            if child is None:
                unresolved.add(scope.prefix + ref)
            elif len(parts) == 2:  # depends_on = [module.x]
                found |= {a for a in known if a.startswith(child.prefix)}
            else:
                output = child.config.get("outputs", {}).get(parts[2], {})
                found |= _resolve_all(
                    list(_references(output)), child, known, unresolved
                )
            continue
        address = scope.prefix + ".".join(parts[:2])
        if address in known:
            found.add(address)
        elif root != "data":
            unresolved.add(scope.prefix + ref)
    return found


def _walk(scope: _Scope) -> Iterator[tuple[_Scope, dict]]:
    for resource in scope.config.get("resources", []):
        yield scope, resource
    for name in scope.config.get("module_calls", {}):
        yield from _walk(_child(scope, name))


def resolve_dependencies(
    configuration: dict, known: set[str]
) -> tuple[set[tuple[str, str]], set[str]]:
    """Return (dependent, dependency) pairs and the references that could not be traced.

    Addresses are configuration addresses, without instance indexes. `known` holds
    those of the managed resources in the plan.
    """
    pairs: set[tuple[str, str]] = set()
    unresolved: set[str] = set()
    for scope, resource in _walk(_Scope(configuration.get("root_module", {}), "")):
        source = scope.prefix + resource.get("address", "")
        if source not in known or resource.get("mode", "managed") != "managed":
            continue
        # Resolved apart: a referenced output must not narrow depends_on = [module.x].
        targets = _resolve_all(list(_references(resource)), scope, known, unresolved)
        targets |= _resolve_all(resource.get("depends_on", []), scope, known, unresolved)
        pairs |= {(source, target) for target in targets if target != source}
    return pairs, unresolved
