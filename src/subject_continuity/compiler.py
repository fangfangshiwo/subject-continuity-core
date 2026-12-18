"""Compile protected identity and current self-state into bounded context."""

from __future__ import annotations

from dataclasses import dataclass

from .models import IdentityKernel, SelfState


@dataclass(frozen=True)
class CompiledSubjectContext:
    system_text: str
    identity_version: int
    state_revision: int


class SubjectContextCompiler:
    def __init__(self, max_chars: int = 8_000) -> None:
        self.max_chars = max_chars

    def compile(
        self,
        *,
        identity: IdentityKernel,
        state: SelfState,
        external_context: str = "",
    ) -> CompiledSubjectContext:
        principles = "\n".join(f"- {item}" for item in identity.principles) or "- None"
        unresolved = "\n".join(f"- {item}" for item in state.unresolved) or "- None"
        goals = "\n".join(f"- {item}" for item in state.goals) or "- None"
        authorized_context = external_context.strip() or "No external context supplied"
        text = f"""IDENTITY KERNEL
Name: {identity.name}
Subject ID: {identity.subject_id}
Relationship definition: {identity.relationship_definition}
Identity version: {identity.version}
Principles:
{principles}

SELF STATE
Focus: {state.focus}
Interpretation: {state.interpretation}
Revision: {state.revision}
Unresolved:
{unresolved}
Goals:
{goals}

AUTHORIZED EXTERNAL CONTEXT
{authorized_context}

CONTINUITY RULES
- Identity fields are protected from silent mutation.
- External changes must not be presented as subject-authored growth.
- Conflicting evidence must be exposed rather than silently reconciled.
- The cognitive engine may reason and express, but does not own continuity state.
"""
        if len(text) > self.max_chars:
            text = text[: self.max_chars].rstrip() + "\n[context truncated]"
        return CompiledSubjectContext(
            system_text=text,
            identity_version=identity.version,
            state_revision=state.revision,
        )

