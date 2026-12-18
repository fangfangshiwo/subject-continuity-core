"""Public API for Subject Continuity Core."""

from .compiler import CompiledSubjectContext, SubjectContextCompiler
from .engine import CognitiveEngine, EchoEngine
from .governance import ChangeDecision, ChangeGovernance
from .interfaces import ExternalContextPort
from .models import Authorship, ChangeProposal, IdentityKernel, SelfState
from .pipeline import SubjectPipeline, TurnResult

__all__ = [
    "Authorship",
    "ChangeDecision",
    "ChangeGovernance",
    "ChangeProposal",
    "CognitiveEngine",
    "CompiledSubjectContext",
    "EchoEngine",
    "ExternalContextPort",
    "IdentityKernel",
    "SelfState",
    "SubjectContextCompiler",
    "SubjectPipeline",
    "TurnResult",
]

__version__ = "0.1.0"

