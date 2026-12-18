"""The kinds of an organization's audit entry.

The proposal types name the decisions on proposals; `reference` is the proposal of a concept
reference. `roles` and `agents` are written by version 1 and read in an upgraded database.
`auth` and `platform` are copies of platform entries, the only kinds that name a platform action.
"""

from __future__ import annotations

from typing import Literal, get_args

AuditKind = Literal[
    "concept",
    "spec",
    "relation",
    "source",
    "bind",
    "attr",
    "change",
    "reference",
    "setting",
    "appearance",
    "company",
    "edit",
    "export",
    "groups",
    "learning",
    "list",
    "speech",
    "auth",
    "platform",
    "roles",
    "agents",
]

AUDIT_KINDS: frozenset[str] = frozenset(get_args(AuditKind))
MIRRORED_KINDS: frozenset[str] = frozenset({"auth", "platform"})
