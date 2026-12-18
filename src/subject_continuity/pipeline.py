"""Orchestrate a subject-continuity turn without owning external context data."""

from __future__ import annotations

from dataclasses import dataclass

from .compiler import SubjectContextCompiler
from .engine import CognitiveEngine
from .interfaces import ExternalContextPort
from .models import IdentityKernel, SelfState


@dataclass(frozen=True)
class TurnResult:
    response: str
    identity_version: int
    state_revision: int


class SubjectPipeline:
    def __init__(
        self,
        *,
        identity: IdentityKernel,
        state: SelfState,
        compiler: SubjectContextCompiler,
        engine: CognitiveEngine,
        external_context: ExternalContextPort | None = None,
    ) -> None:
        self.identity = identity
        self.state = state
        self.compiler = compiler
        self.engine = engine
        self.external_context = external_context

    def run_turn(self, user_input: str) -> TurnResult:
        external = ""
        if self.external_context is not None:
            external = self.external_context.context_for(user_input)
        compiled = self.compiler.compile(
            identity=self.identity,
            state=self.state,
            external_context=external,
        )
        response = self.engine.generate(
            system_context=compiled.system_text,
            user_input=user_input,
        )
        return TurnResult(
            response=response,
            identity_version=compiled.identity_version,
            state_revision=compiled.state_revision,
        )

