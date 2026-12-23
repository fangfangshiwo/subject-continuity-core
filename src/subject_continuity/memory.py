"""Local, user-controlled memory storage for the public community edition.

This module intentionally provides storage and retrieval only.  It never decides
what should become a memory: callers must invoke :meth:`LocalMemoryStore.remember`
explicitly after user confirmation.
"""

from __future__ import annotations

import heapq
import json
import math
import os
import sqlite3
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from .lexical import LexicalQuery

DEFAULT_EMBEDDING_MODEL = "qwen3-embedding:0.6b-q8_0"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def _normalise_text(text: str) -> str:
    return " ".join(text.casefold().split())


def _fts_text(text: str) -> str:
    """Make CJK text searchable with SQLite's built-in unicode61 tokenizer."""

    parts: list[str] = []
    word: list[str] = []
    for character in text.casefold():
        codepoint = ord(character)
        is_cjk = (
            0x3400 <= codepoint <= 0x4DBF
            or 0x4E00 <= codepoint <= 0x9FFF
            or 0xF900 <= codepoint <= 0xFAFF
        )
        if is_cjk:
            if word:
                parts.append("".join(word))
                word.clear()
            parts.append(character)
        elif character.isalnum() or character == "_":
            word.append(character)
        elif word:
            parts.append("".join(word))
            word.clear()
    if word:
        parts.append("".join(word))
    return " ".join(parts)


def _cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


class Embedder(Protocol):
    """Minimal embedding boundary used by the local store."""

    def embed(self, text: str) -> list[float]:
        """Return one finite vector for ``text``."""


class OllamaEmbeddingClient:
    """Small standard-library client for Ollama's local embedding API."""

    def __init__(
        self,
        *,
        model: str = DEFAULT_EMBEDDING_MODEL,
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 10.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def embed(self, text: str) -> list[float]:
        payload = {"model": self.model, "input": text}
        try:
            response = self._post("/api/embed", payload)
            embeddings = response.get("embeddings")
            if isinstance(embeddings, list) and embeddings and isinstance(embeddings[0], list):
                return self._validate_vector(embeddings[0])
        except (RuntimeError, TypeError):
            pass

        # Older Ollama releases expose a singular endpoint and request field.
        response = self._post("/api/embeddings", {"model": self.model, "prompt": text})
        return self._validate_vector(response.get("embedding"))

    def _post(self, path: str, payload: dict[str, str]) -> dict[str, object]:
        request = Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Ollama embedding request failed: {exc}") from exc
        try:
            decoded = json.loads(body)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Ollama returned invalid JSON") from exc
        if not isinstance(decoded, dict):
            raise TypeError("Ollama returned an unexpected response")
        return decoded

    @staticmethod
    def _validate_vector(value: object) -> list[float]:
        if not isinstance(value, list) or not value:
            raise RuntimeError("Ollama returned no embedding")
        vector = [float(item) for item in value]
        if not all(math.isfinite(item) for item in vector):
            raise RuntimeError("Ollama returned a non-finite embedding")
        return vector


@dataclass(frozen=True)
class MemoryRecord:
    memory_id: str
    source_id: str
    content: str
    created_at: str
    updated_at: str
    metadata: dict[str, object]
    has_embedding: bool


@dataclass(frozen=True)
class MemorySearchResult:
    memory: MemoryRecord
    score: float
    keyword_rank: int | None = None
    vector_rank: int | None = None


@dataclass(frozen=True)
class MessageRecord:
    message_id: str
    conversation_id: str
    role: str
    content: str
    created_at: str


class LocalMemoryStore:
    """SQLite-backed memory store with hybrid keyword and vector retrieval."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        embedder: Embedder | None = None,
        rrf_k: int = 60,
        min_vector_similarity: float = 0.4,
    ) -> None:
        if rrf_k < 1:
            raise ValueError("rrf_k must be positive")
        if not -1.0 <= min_vector_similarity <= 1.0:
            raise ValueError("min_vector_similarity must be between -1 and 1")
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder
        self.rrf_k = rrf_k
        self.min_vector_similarity = min_vector_similarity
        self._connection = sqlite3.connect(self.db_path)
        self._connection.row_factory = sqlite3.Row
        self._fts_enabled = False
        self._initialise_schema()
        os.chmod(self.db_path, 0o600)

    def __enter__(self) -> LocalMemoryStore:  # noqa: PYI034 - Python 3.10 has no typing.Self
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._connection.close()

    def _initialise_schema(self) -> None:
        self._connection.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS memories (
                memory_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL UNIQUE,
                content TEXT NOT NULL,
                embedding_json TEXT,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS messages_conversation_idx
                ON messages(conversation_id, created_at);
            """
        )
        try:
            self._connection.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts "
                "USING fts5(memory_id UNINDEXED, search_text)"
            )
            self._fts_enabled = True
            missing = self._connection.execute(
                """
                SELECT memory_id, content FROM memories
                WHERE memory_id NOT IN (SELECT memory_id FROM memories_fts)
                """
            ).fetchall()
            self._connection.executemany(
                "INSERT INTO memories_fts(memory_id, search_text) VALUES (?, ?)",
                [(row["memory_id"], _fts_text(row["content"])) for row in missing],
            )
        except sqlite3.OperationalError:
            self._fts_enabled = False
        self._connection.commit()

    def remember(
        self,
        content: str,
        *,
        source_id: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> MemoryRecord:
        """Persist one explicitly confirmed memory.

        The method is intentionally never called by retrieval or message storage.
        """

        content = content.strip()
        if not content:
            raise ValueError("Memory content cannot be empty")
        source_id = source_id.strip() if source_id is not None else _new_id("src")
        if not source_id:
            raise ValueError("source_id cannot be empty")
        if len(source_id) > 128 or not all(
            character.isalnum() or character in "._:/-" for character in source_id
        ):
            raise ValueError(
                "source_id may contain only letters, numbers, '.', '_', ':', '/', and '-'"
            )
        metadata = dict(metadata or {})
        embedding = self._safe_embed(content)
        memory_id = _new_id("mem")
        timestamp = _utc_now()
        try:
            with self._connection:
                self._connection.execute(
                    """
                    INSERT INTO memories(
                        memory_id, source_id, content, embedding_json, metadata_json,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        memory_id,
                        source_id,
                        content,
                        json.dumps(embedding) if embedding is not None else None,
                        json.dumps(metadata, ensure_ascii=False, sort_keys=True),
                        timestamp,
                        timestamp,
                    ),
                )
                if self._fts_enabled:
                    self._connection.execute(
                        "INSERT INTO memories_fts(memory_id, search_text) VALUES (?, ?)",
                        (memory_id, _fts_text(content)),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"source_id already exists: {source_id}") from exc
        return self.get(memory_id)

    def update(
        self,
        memory_id: str,
        content: str,
        *,
        metadata: dict[str, object] | None = None,
    ) -> MemoryRecord:
        """Replace one user-selected memory while preserving its source identity."""

        existing = self.get(memory_id)
        content = content.strip()
        if not content:
            raise ValueError("Memory content cannot be empty")
        next_metadata = existing.metadata if metadata is None else dict(metadata)
        embedding = self._safe_embed(content)
        timestamp = _utc_now()
        with self._connection:
            self._connection.execute(
                """
                UPDATE memories
                SET content = ?, embedding_json = ?, metadata_json = ?, updated_at = ?
                WHERE memory_id = ?
                """,
                (
                    content,
                    json.dumps(embedding) if embedding is not None else None,
                    json.dumps(next_metadata, ensure_ascii=False, sort_keys=True),
                    timestamp,
                    memory_id,
                ),
            )
            if self._fts_enabled:
                self._connection.execute(
                    "DELETE FROM memories_fts WHERE memory_id = ?", (memory_id,)
                )
                self._connection.execute(
                    "INSERT INTO memories_fts(memory_id, search_text) VALUES (?, ?)",
                    (memory_id, _fts_text(content)),
                )
        return self.get(memory_id)

    def get(self, memory_id: str) -> MemoryRecord:
        row = self._connection.execute(
            "SELECT * FROM memories WHERE memory_id = ?", (memory_id,)
        ).fetchone()
        if row is None:
            raise KeyError(memory_id)
        return self._memory_from_row(row)

    def list_memories(self, *, limit: int = 100) -> list[MemoryRecord]:
        if limit < 1:
            return []
        rows = self._connection.execute(
            "SELECT * FROM memories ORDER BY created_at DESC, memory_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [self._memory_from_row(row) for row in rows]

    def forget(self, memory_id: str) -> bool:
        with self._connection:
            cursor = self._connection.execute(
                "DELETE FROM memories WHERE memory_id = ?", (memory_id,)
            )
            if cursor.rowcount and self._fts_enabled:
                self._connection.execute(
                    "DELETE FROM memories_fts WHERE memory_id = ?", (memory_id,)
                )
        return bool(cursor.rowcount)

    def record_message(self, conversation_id: str, role: str, content: str) -> MessageRecord:
        conversation_id = conversation_id.strip()
        role = role.strip()
        content = content.strip()
        if not conversation_id or not role or not content:
            raise ValueError("conversation_id, role, and content are required")
        message = MessageRecord(
            message_id=_new_id("msg"),
            conversation_id=conversation_id,
            role=role,
            content=content,
            created_at=_utc_now(),
        )
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO messages(message_id, conversation_id, role, content, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    message.message_id,
                    message.conversation_id,
                    message.role,
                    message.content,
                    message.created_at,
                ),
            )
        return message

    def add_message(self, conversation_id: str, role: str, content: str) -> MessageRecord:
        """Compatibility alias for callers that prefer an ``add_*`` verb."""

        return self.record_message(conversation_id, role, content)

    def list_messages(self, conversation_id: str, *, limit: int = 100) -> list[MessageRecord]:
        if limit < 1:
            return []
        rows = self._connection.execute(
            """
            SELECT * FROM messages WHERE conversation_id = ?
            ORDER BY created_at DESC, message_id DESC LIMIT ?
            """,
            (conversation_id, limit),
        ).fetchall()
        rows.reverse()
        return [
            MessageRecord(
                message_id=row["message_id"],
                conversation_id=row["conversation_id"],
                role=row["role"],
                content=row["content"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def search(self, query: str, *, limit: int = 5) -> list[MemorySearchResult]:
        query = query.strip()
        if not query or limit < 1:
            return []
        candidate_limit = max(limit * 4, 20)
        plan = LexicalQuery.parse(query)
        keyword_ids = self._keyword_search(plan, candidate_limit)
        vector_ids = self._vector_search(query, plan, candidate_limit)

        ranks: dict[str, dict[str, int]] = {}
        for rank, memory_id in enumerate(keyword_ids, start=1):
            ranks.setdefault(memory_id, {})["keyword"] = rank
        for rank, memory_id in enumerate(vector_ids, start=1):
            ranks.setdefault(memory_id, {})["vector"] = rank

        results: list[MemorySearchResult] = []
        for memory_id, sources in ranks.items():
            score = sum(1.0 / (self.rrf_k + rank) for rank in sources.values())
            results.append(
                MemorySearchResult(
                    memory=self.get(memory_id),
                    score=score,
                    keyword_rank=sources.get("keyword"),
                    vector_rank=sources.get("vector"),
                )
            )
        results.sort(key=lambda result: (-result.score, result.memory.memory_id))

        deduplicated: list[MemorySearchResult] = []
        seen: set[str] = set()
        for result in results:
            normalised = _normalise_text(result.memory.content)
            if normalised in seen:
                continue
            seen.add(normalised)
            deduplicated.append(result)
            if len(deduplicated) == limit:
                break
        return deduplicated

    def context_for(self, user_input: str, *, limit: int = 5) -> str:
        """Implement the public opaque-context port using read-only retrieval."""

        results = self.search(user_input, limit=limit)
        if not results:
            return ""
        lines = ["User-confirmed local memories / 用户确认的本地记忆:"]
        lines.extend(
            f"- [source_id={result.memory.source_id}] {result.memory.content}" for result in results
        )
        return "\n".join(lines)

    def _safe_embed(self, text: str) -> list[float] | None:
        if self.embedder is None:
            return None
        try:
            vector = [float(value) for value in self.embedder.embed(text)]
        except (OSError, RuntimeError, TypeError, ValueError):
            return None
        if not vector or not all(math.isfinite(value) for value in vector):
            return None
        return vector

    def _keyword_search(self, plan: LexicalQuery, limit: int) -> list[str]:
        if not plan.terms:
            return []

        def rank(rows: Iterable[sqlite3.Row]) -> list[str]:
            # Stable ties preserve BM25 order. Keep the scan fallback bounded in memory.
            matches = (
                (score, row["memory_id"])
                for row in rows
                if (score := plan.score(row["content"])) is not None
            )
            return [item[1] for item in heapq.nlargest(limit, matches, key=lambda x: x[0])]

        if self._fts_enabled:
            try:
                candidates: dict[str, sqlite3.Row] = {}
                for expression in plan.expressions():
                    rows = self._connection.execute(
                        """
                        SELECT m.memory_id, m.content
                        FROM memories_fts JOIN memories AS m USING (memory_id)
                        WHERE memories_fts MATCH ?
                        ORDER BY instr(lower(m.content), lower(?)) > 0 DESC,
                                 bm25(memories_fts), m.rowid
                        LIMIT ?
                        """,
                        (expression, plan.literal, limit * 4),
                    )
                    for row in rows:
                        candidates.setdefault(row["memory_id"], row)
                return rank(candidates.values())
            except sqlite3.OperationalError:
                pass

        return rank(
            self._connection.execute("SELECT memory_id, content FROM memories ORDER BY rowid")
        )

    def _vector_search(self, query: str, plan: LexicalQuery, limit: int) -> list[str]:
        query_vector = self._safe_embed(query)
        if query_vector is None:
            return []
        rows = self._connection.execute(
            "SELECT memory_id, content, embedding_json FROM memories WHERE embedding_json IS NOT NULL"
        )
        scored: list[tuple[float, str]] = []
        for row in rows:
            if not plan.allows(row["content"]):
                continue
            try:
                vector = [float(value) for value in json.loads(row["embedding_json"])]
            except (TypeError, ValueError, json.JSONDecodeError):
                continue
            similarity = _cosine_similarity(query_vector, vector)
            if similarity >= self.min_vector_similarity:
                scored.append((similarity, row["memory_id"]))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [memory_id for _, memory_id in scored[:limit]]

    @staticmethod
    def _memory_from_row(row: sqlite3.Row) -> MemoryRecord:
        try:
            metadata = json.loads(row["metadata_json"])
        except (TypeError, json.JSONDecodeError):
            metadata = {}
        if not isinstance(metadata, dict):
            metadata = {}
        return MemoryRecord(
            memory_id=row["memory_id"],
            source_id=row["source_id"],
            content=row["content"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            metadata=metadata,
            has_embedding=row["embedding_json"] is not None,
        )
