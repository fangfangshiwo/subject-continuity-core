"""Models for identity, state, and traceable change authorship."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Authorship(str, Enum):
    USER = "user"
    SUBJECT = "subject"
    MODEL = "model"
    SYSTEM = "system"


@dataclass(frozen=True)
class IdentityKernel:
    subject_id: str
    name: str
    relationship_definition: str
    principles: tuple[str, ...]
    protected_fields: tuple[str, ...] = (
        "subject_id",
        "name",
        "relationship_definition",
        "principles",
    )
    version: int = 1

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "IdentityKernel":
        return cls(
            subject_id=str(data["subject_id"]),
            name=str(data["name"]),
            relationship_definition=str(data["relationship_definition"]),
            principles=tuple(data.get("principles", [])),
            protected_fields=tuple(data.get("protected_fields", cls.protected_fields)),
            version=int(data.get("version", 1)),
        )

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["principles"] = list(self.principles)
        payload["protected_fields"] = list(self.protected_fields)
        return payload


@dataclass(frozen=True)
class SelfState:
    focus: str
    unresolved: tuple[str, ...] = ()
    goals: tuple[str, ...] = ()
    interpretation: str = ""
    revision: int = 1
    updated_at: str = field(default_factory=utc_now)

    @classmethod
    def empty(cls) -> "SelfState":
        return cls(focus="No active focus")


@dataclass(frozen=True)
class ChangeProposal:
    target: str
    before: Any
    after: Any
    authorship: Authorship
    reason: str
    source: str
    proposal_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.target.strip():
            raise ValueError("Change target cannot be empty")
        if not self.reason.strip():
            raise ValueError("Change reason cannot be empty")
        if not self.source.strip():
            raise ValueError("Change source cannot be empty")

