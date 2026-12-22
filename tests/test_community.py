from __future__ import annotations

import json
import stat
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from subject_continuity import community
from subject_continuity.cli import _handle_chat_command, main
from subject_continuity.community import (
    CommunityChat,
    CommunityConfig,
    CommunityMemoryContext,
    ConfigStore,
    OllamaChatEngine,
    OpenAICompatibleEngine,
    resolve_home,
)


@dataclass(frozen=True)
class FakeMemory:
    memory_id: str
    source_id: str
    content: str


@dataclass(frozen=True)
class FakeSearchResult:
    memory: FakeMemory
    score: float = 1.0


class FakeStore:
    def __init__(self) -> None:
        self.records: list[FakeMemory] = []
        self.remember_calls: list[str] = []
        self.messages: list[tuple[str, str, str]] = []

    def search(self, query: str, *, limit: int = 5) -> list[FakeSearchResult]:
        del query
        return [FakeSearchResult(item) for item in self.records[:limit]]

    def remember(self, content: str, *, source_id: str | None = None) -> FakeMemory:
        self.remember_calls.append(content)
        record = FakeMemory(
            memory_id=f"mem_{len(self.records) + 1}",
            source_id=source_id or f"src_{len(self.records) + 1}",
            content=content,
        )
        self.records.append(record)
        return record

    def list_memories(self, *, limit: int = 100) -> list[FakeMemory]:
        return self.records[:limit]

    def update(self, memory_id: str, content: str) -> FakeMemory:
        for index, item in enumerate(self.records):
            if item.memory_id == memory_id:
                updated = FakeMemory(item.memory_id, item.source_id, content)
                self.records[index] = updated
                return updated
        raise KeyError(memory_id)

    def forget(self, memory_id: str) -> bool:
        before = len(self.records)
        self.records = [item for item in self.records if item.memory_id != memory_id]
        return len(self.records) != before

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        self.messages.append((conversation_id, role, content))

    def list_messages(self, conversation_id: str, *, limit: int = 100) -> list[SimpleNamespace]:
        matching = [item for item in self.messages if item[0] == conversation_id][-limit:]
        return [SimpleNamespace(role=role, content=content) for _, role, content in matching]


class InspectingEngine:
    def __init__(self) -> None:
        self.system_context = ""

    def generate(self, *, system_context: str, user_input: str) -> str:
        self.system_context = system_context
        return f"answer:{user_input}"


def test_config_store_is_private_and_round_trips(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    store = ConfigStore(path)
    config = CommunityConfig(
        provider="openai_compatible",
        base_url="https://example.test/v1",
        model="example",
        api_key="private-value",
    )

    store.save(config)

    assert store.load() == config
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text())["api_key"] == "private-value"


def test_resolve_home_uses_environment(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SCC_HOME", str(tmp_path))
    assert resolve_home() == tmp_path


def test_memory_context_includes_source_ids() -> None:
    store = FakeStore()
    store.records.append(FakeMemory("mem_1", "src_user_1", "Purple is preferred"))

    context = CommunityMemoryContext(store).context_for("colour")

    assert "src_user_1" in context
    assert "Purple is preferred" in context


def test_chat_retrieves_and_records_messages_without_automatic_memory_write() -> None:
    store = FakeStore()
    store.records.append(FakeMemory("mem_1", "src_1", "The project colour is purple"))
    engine = InspectingEngine()
    chat = CommunityChat(store=store, engine=engine, subject_name="Aurora")

    result = chat.ask("What colour is the project?")

    assert result.response == "answer:What colour is the project?"
    assert "[src_1] The project colour is purple" in engine.system_context
    assert store.remember_calls == []
    assert [message[1] for message in store.messages] == ["user", "assistant"]

    chat.ask("And why?")

    assert "RECENT CONVERSATION (SESSION ONLY)" in engine.system_context
    assert "- user: What colour is the project?" in engine.system_context
    assert "- assistant: answer:What colour is the project?" in engine.system_context
    assert store.remember_calls == []


def test_cli_home_is_private(tmp_path: Path) -> None:
    home = tmp_path / "private-home"

    assert main(["--home", str(home), "init"]) == 0

    assert stat.S_IMODE(home.stat().st_mode) == 0o700
    assert stat.S_IMODE((home / "memory.sqlite3").stat().st_mode) == 0o600


def test_openai_compatible_engine_sends_system_and_user(monkeypatch) -> None:
    captured = {}

    def fake_post(url, payload, headers=None):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(community, "_post_json", fake_post)
    engine = OpenAICompatibleEngine(
        base_url="https://example.test/v1", model="test-model", api_key="secret"
    )

    assert engine.generate(system_context="system", user_input="hello") == "ok"
    assert captured["url"] == "https://example.test/v1/chat/completions"
    assert captured["headers"] == {"Authorization": "Bearer secret"}
    assert captured["payload"]["messages"][0]["content"] == "system"


def test_ollama_engine_uses_non_streaming_chat(monkeypatch) -> None:
    captured = {}

    def fake_post(url, payload, headers=None):
        captured.update(url=url, payload=payload, headers=headers)
        return {"message": {"content": "local"}}

    monkeypatch.setattr(community, "_post_json", fake_post)
    engine = OllamaChatEngine(base_url="http://localhost:11434", model="qwen")

    assert engine.generate(system_context="system", user_input="hello") == "local"
    assert captured["url"].endswith("/api/chat")
    assert captured["payload"]["stream"] is False


def test_configure_output_never_prints_api_key(tmp_path: Path, capsys) -> None:
    result = main(
        [
            "--home",
            str(tmp_path),
            "configure",
            "--provider",
            "openai_compatible",
            "--base-url",
            "https://example.test/v1",
            "--model",
            "model",
            "--api-key",
            "do-not-print-me",
        ]
    )

    output = capsys.readouterr()
    assert result == 0
    assert "do-not-print-me" not in output.out
    assert "do-not-print-me" not in output.err


def test_remember_command_is_explicit_write(capsys) -> None:
    store = FakeStore()

    assert _handle_chat_command("/remember Keep this", store) is True

    assert store.remember_calls == ["Keep this"]
    assert "Saved user-confirmed memory" in capsys.readouterr().out


def test_update_command_changes_only_the_selected_memory(capsys) -> None:
    store = FakeStore()
    stored = store.remember("old content")

    assert _handle_chat_command(f"/update {stored.memory_id} new content", store) is True

    assert store.records[0].content == "new content"
    assert "Updated user-confirmed memory" in capsys.readouterr().out
