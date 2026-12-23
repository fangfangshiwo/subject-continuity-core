"""Public API for Subject Continuity Core."""

from .community import (
    CommunityChat,
    CommunityConfig,
    CommunityMemoryContext,
    OllamaChatEngine,
    OpenAICompatibleEngine,
)
from .compiler import CompiledSubjectContext, SubjectContextCompiler
from .engine import CognitiveEngine, EchoEngine
from .governance import ChangeDecision, ChangeGovernance
from .interfaces import ExternalContextPort
from .memory import (
    LocalMemoryStore,
    MemoryRecord,
    MemorySearchResult,
    OllamaEmbeddingClient,
)
from .models import Authorship, ChangeProposal, IdentityKernel, SelfState
from .pipeline import SubjectPipeline, TurnResult

__all__ = [
    "Authorship",
    "ChangeDecision",
    "ChangeGovernance",
    "ChangeProposal",
    "CognitiveEngine",
    "CommunityChat",
    "CommunityConfig",
    "CommunityMemoryContext",
    "CompiledSubjectContext",
    "EchoEngine",
    "ExternalContextPort",
    "IdentityKernel",
    "LocalMemoryStore",
    "MemoryRecord",
    "MemorySearchResult",
    "OllamaChatEngine",
    "OllamaEmbeddingClient",
    "OpenAICompatibleEngine",
    "SelfState",
    "SubjectContextCompiler",
    "SubjectPipeline",
    "TurnResult",
]

__version__ = "0.2.1"
