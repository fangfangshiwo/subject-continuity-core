from __future__ import annotations

from pathlib import Path

from subject_continuity.memory import LocalMemoryStore, OllamaEmbeddingClient


class KeywordEmbedder:
    def embed(self, text: str) -> list[float]:
        lowered = text.casefold()
        return [
            float("purple" in lowered or "紫" in lowered),
            float("cat" in lowered or "猫" in lowered),
            1.0,
        ]


class BrokenEmbedder:
    def embed(self, text: str) -> list[float]:
        raise RuntimeError("offline")


def test_ollama_embedding_client_supports_legacy_endpoint(monkeypatch) -> None:
    client = OllamaEmbeddingClient()
    calls: list[str] = []

    def fake_post(path: str, payload: dict[str, str]) -> dict[str, object]:
        del payload
        calls.append(path)
        if path == "/api/embed":
            raise RuntimeError("new endpoint unavailable")
        return {"embedding": [1.0, 2.0]}

    monkeypatch.setattr(client, "_post", fake_post)

    assert client.embed("hello") == [1.0, 2.0]
    assert calls == ["/api/embed", "/api/embeddings"]


def test_memory_crud_persists_with_source_id(tmp_path: Path) -> None:
    database = tmp_path / "memory.sqlite3"
    with LocalMemoryStore(database) as store:
        memory = store.remember(
            "The project colour is purple.",
            source_id="manual:test",
            metadata={"confirmed": True},
        )
        assert memory.source_id == "manual:test"
        assert memory.metadata == {"confirmed": True}
        assert not memory.has_embedding

    with LocalMemoryStore(database) as reopened:
        assert reopened.get(memory.memory_id).content.endswith("purple.")
        updated = reopened.update(memory.memory_id, "The project colour is violet.")
        assert updated.source_id == "manual:test"
        assert updated.content.endswith("violet.")
        assert reopened.search("violet")[0].memory.memory_id == memory.memory_id
        assert reopened.search("purple") == []
        assert reopened.forget(memory.memory_id)
        assert not reopened.forget(memory.memory_id)
        assert reopened.list_memories() == []


def test_source_id_rejects_context_control_characters(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3") as store:
        try:
            store.remember("safe content", source_id="bad\nsource")
        except ValueError as exc:
            assert "source_id" in str(exc)
        else:
            raise AssertionError("source_id with a newline must be rejected")


def test_source_id_must_be_unique(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3") as store:
        store.remember("first", source_id="manual:unique")
        try:
            store.remember("second", source_id="manual:unique")
        except ValueError as exc:
            assert "already exists" in str(exc)
        else:
            raise AssertionError("duplicate source_id must be rejected")


def test_keyword_search_supports_chinese_and_context_sources(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3") as store:
        store.remember("我每天早上九点处理猫舍工作", source_id="manual:cat-routine")
        store.remember("我最喜欢的项目颜色是紫色", source_id="manual:colour")

        results = store.search("猫舍", limit=2)

        assert [result.memory.source_id for result in results] == ["manual:cat-routine"]
        assert "source_id=manual:cat-routine" in store.context_for("猫舍")


def test_hybrid_search_uses_vectors_and_deduplicates_content(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3", embedder=KeywordEmbedder()) as store:
        first = store.remember("Cats are part of the project.", source_id="manual:first")
        store.remember("Cats are part of the project.", source_id="manual:duplicate")
        store.remember("The colour is purple.", source_id="manual:colour")

        results = store.search("cat", limit=5)

        assert len([r for r in results if r.memory.content.startswith("Cats")]) == 1
        assert results[0].keyword_rank is not None
        assert results[0].vector_rank is not None
        assert first.has_embedding


def test_embedding_failure_falls_back_to_keyword_search(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3", embedder=BrokenEmbedder()) as store:
        memory = store.remember("fallback keyword works", source_id="manual:fallback")
        results = store.search("fallback")

        assert not memory.has_embedding
        assert results[0].memory.source_id == "manual:fallback"
        assert results[0].vector_rank is None


def test_vector_similarity_floor_excludes_unrelated_memories(tmp_path: Path) -> None:
    class SeparatedEmbedder:
        def embed(self, text: str) -> list[float]:
            return [1.0, 0.0] if "target" in text else [0.0, 1.0]

    with LocalMemoryStore(
        tmp_path / "memory.sqlite3",
        embedder=SeparatedEmbedder(),
        min_vector_similarity=0.4,
    ) as store:
        store.remember("target fact", source_id="manual:target")
        store.remember("unrelated fact", source_id="manual:other")

        results = store.search("target question", limit=5)

        assert [result.memory.source_id for result in results] == ["manual:target"]


def test_messages_are_separate_from_explicit_memories(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3") as store:
        store.record_message("conversation-1", "user", "Do not save me automatically")
        store.record_message("conversation-1", "assistant", "Acknowledged")

        messages = store.list_messages("conversation-1")

        assert [message.role for message in messages] == ["user", "assistant"]
        assert store.list_memories() == []


def test_message_limit_returns_most_recent_messages_in_order(tmp_path: Path) -> None:
    with LocalMemoryStore(tmp_path / "memory.sqlite3") as store:
        store.record_message("conversation-1", "user", "first")
        store.record_message("conversation-1", "assistant", "second")
        store.record_message("conversation-1", "user", "third")

        messages = store.list_messages("conversation-1", limit=2)

        assert [message.content for message in messages] == ["second", "third"]
