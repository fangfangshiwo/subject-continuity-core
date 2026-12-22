"""Runnable community layer for local memory and replaceable chat engines.

This module intentionally provides only user-controlled memory operations.  It
does not decide which facts deserve promotion and it has no authority to alter
the subject identity or self-state.
"""

from __future__ import annotations

import json
import os
import stat
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib import error, request
from uuid import uuid4

from .compiler import SubjectContextCompiler
from .engine import CognitiveEngine, EchoEngine
from .models import IdentityKernel, SelfState
from .pipeline import SubjectPipeline, TurnResult

DEFAULT_EMBEDDING_MODEL = "qwen3-embedding:0.6b-q8_0"


def resolve_home(value: str | Path | None = None) -> Path:
    """Resolve the local application directory without creating it."""

    if value is not None:
        return Path(value).expanduser()
    configured = os.environ.get("SCC_HOME")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".subject-continuity"


@dataclass(frozen=True)
class CommunityConfig:
    """Non-secret and secret model settings stored only on the local machine."""

    provider: str = "echo"
    base_url: str = "http://localhost:11434"
    model: str = ""
    api_key: str = ""
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    subject_name: str = "Local Subject"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> CommunityConfig:
        known = {key: payload[key] for key in asdict(cls()) if key in payload}
        return cls(**known)


class ConfigStore:
    """Read and atomically write a private JSON configuration file."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> CommunityConfig:
        if not self.path.exists():
            return CommunityConfig()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise TypeError("Config must contain a JSON object")
        return CommunityConfig.from_dict(payload)

    def save(self, config: CommunityConfig) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(asdict(config), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.chmod(temporary, stat.S_IRUSR | stat.S_IWUSR)
        temporary.replace(self.path)
        os.chmod(self.path, stat.S_IRUSR | stat.S_IWUSR)


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> Any:
    body = json.dumps(payload).encode("utf-8")
    outgoing_headers = {"Content-Type": "application/json"}
    outgoing_headers.update(headers or {})
    http_request = request.Request(url, data=body, headers=outgoing_headers, method="POST")
    try:
        with request.urlopen(http_request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Model endpoint returned HTTP {exc.code}: {detail[:300]}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Cannot reach model endpoint: {exc.reason}") from exc


class OpenAICompatibleEngine:
    """Minimal adapter for OpenAI-compatible chat-completions endpoints."""

    def __init__(self, *, base_url: str, model: str, api_key: str = "") -> None:
        if not model.strip():
            raise ValueError("A model name is required for openai_compatible")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key

    def generate(self, *, system_context: str, user_input: str) -> str:
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = _post_json(
            f"{self.base_url}/chat/completions",
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_context},
                    {"role": "user", "content": user_input},
                ],
            },
            headers,
        )
        try:
            return str(payload["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Unexpected OpenAI-compatible response") from exc


class OllamaChatEngine:
    """Minimal adapter for Ollama's local chat endpoint."""

    def __init__(self, *, base_url: str, model: str) -> None:
        if not model.strip():
            raise ValueError("A model name is required for ollama")
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, *, system_context: str, user_input: str) -> str:
        payload = _post_json(
            f"{self.base_url}/api/chat",
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_context},
                    {"role": "user", "content": user_input},
                ],
                "stream": False,
            },
        )
        try:
            return str(payload["message"]["content"])
        except (KeyError, TypeError) as exc:
            raise RuntimeError("Unexpected Ollama response") from exc


def build_engine(config: CommunityConfig) -> CognitiveEngine:
    provider = config.provider.strip().lower().replace("-", "_")
    if provider == "echo":
        return EchoEngine()
    if provider in {"openai", "openai_compatible"}:
        return OpenAICompatibleEngine(
            base_url=config.base_url,
            model=config.model,
            api_key=config.api_key,
        )
    if provider == "ollama":
        return OllamaChatEngine(base_url=config.base_url, model=config.model)
    raise ValueError(f"Unsupported provider: {config.provider}")


class MemoryStore(Protocol):
    def search(self, query: str, limit: int = 5) -> list[Any]: ...

    def remember(self, content: str, source_id: str | None = None) -> Any: ...

    def update(self, memory_id: str, content: str) -> Any: ...

    def list_memories(self, limit: int = 100) -> list[Any]: ...

    def forget(self, memory_id: str) -> bool: ...

    def list_messages(self, conversation_id: str, limit: int = 100) -> list[Any]: ...


def _result_fields(result: Any) -> tuple[str, str]:
    item = getattr(result, "memory", getattr(result, "record", result))
    content = str(getattr(item, "content", "")).strip()
    source_id = str(
        getattr(item, "source_id", "")
        or getattr(result, "source_id", "")
        or getattr(item, "memory_id", "")
        or getattr(item, "id", "")
        or "unknown"
    )
    return source_id, content


class CommunityMemoryContext:
    """Expose retrieved evidence and bounded recent chat through the context port."""

    def __init__(
        self,
        store: MemoryStore,
        *,
        limit: int = 5,
        conversation_id: str | None = None,
        history_limit: int = 8,
        history_char_limit: int = 2_400,
    ) -> None:
        self.store = store
        self.limit = limit
        self.conversation_id = conversation_id
        self.history_limit = history_limit
        self.history_char_limit = history_char_limit

    def context_for(self, user_input: str) -> str:
        matches = self.store.search(user_input, limit=self.limit)
        memory_lines: list[str] = []
        for result in matches:
            source_id, content = _result_fields(result)
            if content:
                memory_lines.append(f"- [{source_id}] {content}")

        sections: list[str] = []
        if memory_lines:
            sections.append("USER-CONFIRMED MEMORY EVIDENCE\n" + "\n".join(memory_lines))

        history_lines: list[str] = []
        list_messages = getattr(self.store, "list_messages", None)
        if self.conversation_id and callable(list_messages):
            messages = list_messages(self.conversation_id, limit=self.history_limit)
            remaining = self.history_char_limit
            for message in messages:
                role = str(getattr(message, "role", "unknown"))
                content = " ".join(str(getattr(message, "content", "")).split())
                if not content or remaining <= 0:
                    continue
                content = content[: min(500, remaining)]
                history_lines.append(f"- {role}: {content}")
                remaining -= len(content)
        if history_lines:
            sections.append("RECENT CONVERSATION (SESSION ONLY)\n" + "\n".join(history_lines))

        if not sections:
            return "No relevant user-confirmed memory found."
        return "\n\n".join(sections)


class CommunityChat:
    """A chat session that retrieves memory but never writes it automatically."""

    def __init__(
        self,
        *,
        store: MemoryStore,
        engine: CognitiveEngine,
        subject_name: str = "Local Subject",
        conversation_id: str | None = None,
    ) -> None:
        self.store = store
        self.conversation_id = conversation_id or f"chat_{uuid4().hex}"
        self.pipeline = SubjectPipeline(
            identity=IdentityKernel(
                subject_id="community-local-subject",
                name=subject_name,
                relationship_definition="User-controlled local memory assistant",
                principles=(
                    "Use only user-confirmed long-term memories as evidence",
                    "Show memory source identifiers when they affect an answer",
                    "Never silently rewrite identity or memory",
                ),
            ),
            state=SelfState(
                focus="Answer the current user while preserving source traceability",
                goals=("Keep long-term memory writes under explicit user control",),
            ),
            compiler=SubjectContextCompiler(),
            engine=engine,
            external_context=CommunityMemoryContext(
                store,
                conversation_id=self.conversation_id,
            ),
        )

    def ask(self, user_input: str) -> TurnResult:
        result = self.pipeline.run_turn(user_input)
        add_message = getattr(self.store, "add_message", None)
        if callable(add_message):
            add_message(self.conversation_id, "user", user_input)
            add_message(self.conversation_id, "assistant", result.response)
        return result
