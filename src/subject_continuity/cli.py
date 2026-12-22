"""Command-line interface for the independently runnable community edition."""

from __future__ import annotations

import argparse
import getpass
import os
import stat
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from .community import (
    CommunityChat,
    CommunityConfig,
    ConfigStore,
    _result_fields,
    build_engine,
    resolve_home,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="subject-continuity",
        description="Local, user-controlled community memory for replaceable chat models.",
    )
    parser.add_argument(
        "--home",
        help="Local data directory (default: SCC_HOME or ~/.subject-continuity)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="Create the local database and private config")

    configure = subparsers.add_parser("configure", help="Configure the chat model")
    configure.add_argument("--provider", choices=("echo", "openai_compatible", "ollama"))
    configure.add_argument("--base-url")
    configure.add_argument("--model")
    configure.add_argument("--api-key")
    configure.add_argument("--embedding-model")
    configure.add_argument("--subject-name")

    subparsers.add_parser("chat", help="Start an interactive memory-enabled chat")
    subparsers.add_parser("doctor", help="Check local configuration and storage")

    remember = subparsers.add_parser("remember", help="Save one user-confirmed memory")
    remember.add_argument("text")
    remember.add_argument("--source-id")

    search = subparsers.add_parser("search", help="Search confirmed memories")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=5)

    subparsers.add_parser("memories", help="List confirmed memories")

    update = subparsers.add_parser("update", help="Replace one confirmed memory")
    update.add_argument("memory_id")
    update.add_argument("text")

    forget = subparsers.add_parser("forget", help="Delete one confirmed memory")
    forget.add_argument("memory_id")
    return parser


def _config_store(home: Path) -> ConfigStore:
    return ConfigStore(home / "config.json")


def _secure_home(home: Path) -> None:
    home.mkdir(parents=True, exist_ok=True)
    os.chmod(home, stat.S_IRWXU)


def _embedding_client(config: CommunityConfig) -> Any | None:
    if not config.embedding_model.strip():
        return None
    from .memory import OllamaEmbeddingClient

    return OllamaEmbeddingClient(model=config.embedding_model)


def _memory_store(home: Path, config: CommunityConfig) -> Any:
    from .memory import LocalMemoryStore

    return LocalMemoryStore(
        home / "memory.sqlite3",
        embedder=_embedding_client(config),
    )


def _init(home: Path) -> int:
    _secure_home(home)
    config_store = _config_store(home)
    config = config_store.load()
    if not config_store.path.exists():
        config_store.save(config)
    store = _memory_store(home, config)
    close = getattr(store, "close", None)
    if callable(close):
        close()
    print(f"Initialized local community memory in {home}")
    print(f"Embedding model: {config.embedding_model or 'disabled'}")
    return 0


def _configure(home: Path, args: argparse.Namespace) -> int:
    store = _config_store(home)
    current = store.load()
    provider = args.provider
    base_url = args.base_url
    model = args.model
    api_key = args.api_key
    embedding_model = args.embedding_model
    subject_name = args.subject_name

    if provider is None and sys.stdin.isatty():
        provider = input(f"Provider [{current.provider}]: ").strip() or current.provider
        default_url = "http://localhost:11434" if provider == "ollama" else current.base_url
        base_url = input(f"Base URL [{default_url}]: ").strip() or default_url
        model = input(f"Model [{current.model}]: ").strip() or current.model
        if provider == "openai_compatible":
            entered = getpass.getpass("API key [leave blank to keep current]: ")
            api_key = entered or current.api_key
        embedding_model = (
            input(f"Embedding model [{current.embedding_model}]: ").strip()
            or current.embedding_model
        )
        entered_name = input(f"Subject name [{current.subject_name}]: ").strip()
        subject_name = entered_name or current.subject_name

    updated = replace(
        current,
        provider=provider if provider is not None else current.provider,
        base_url=base_url if base_url is not None else current.base_url,
        model=model if model is not None else current.model,
        api_key=api_key if api_key is not None else current.api_key,
        embedding_model=(
            embedding_model if embedding_model is not None else current.embedding_model
        ),
        subject_name=subject_name if subject_name is not None else current.subject_name,
    )
    build_engine(updated)
    store.save(updated)
    print(f"Saved provider={updated.provider}, model={updated.model or '(offline echo)'}")
    print("API key was stored locally and was not displayed.")
    return 0


def _display_record(record: Any) -> None:
    source_id, content = _result_fields(record)
    item = getattr(record, "memory", getattr(record, "record", record))
    memory_id = str(getattr(item, "memory_id", "") or getattr(item, "id", "") or source_id)
    print(f"[{memory_id}] source={source_id} {content}")


def _handle_chat_command(line: str, store: Any) -> bool:
    command, _, value = line.partition(" ")
    value = value.strip()
    if command == "/exit":
        return False
    if command == "/remember":
        if not value:
            print("Usage: /remember <text>")
        else:
            record = store.remember(value)
            print("Saved user-confirmed memory:")
            _display_record(record)
        return True
    if command == "/memories":
        records = store.list_memories(limit=100)
        if not records:
            print("No confirmed memories.")
        for record in records:
            _display_record(record)
        return True
    if command == "/search":
        if not value:
            print("Usage: /search <query>")
        else:
            matches = store.search(value, limit=5)
            if not matches:
                print("No matching memories.")
            for record in matches:
                _display_record(record)
        return True
    if command == "/update":
        memory_id, _, content = value.partition(" ")
        if not memory_id or not content.strip():
            print("Usage: /update <memory_id> <text>")
        else:
            try:
                record = store.update(memory_id, content.strip())
            except KeyError:
                print("Memory not found.")
            else:
                print("Updated user-confirmed memory:")
                _display_record(record)
        return True
    if command == "/forget":
        if not value:
            print("Usage: /forget <memory_id>")
        else:
            print("Deleted." if store.forget(value) else "Memory not found.")
        return True
    print("Unknown command. Use /remember, /memories, /search, /update, /forget, or /exit.")
    return True


def _chat(home: Path) -> int:
    config = _config_store(home).load()
    store = _memory_store(home, config)
    session = CommunityChat(
        store=store,
        engine=build_engine(config),
        subject_name=config.subject_name,
    )
    print("Community Memory chat started. Long-term writes require /remember.")
    try:
        while True:
            line = input("you> ").strip()
            if not line:
                continue
            if line.startswith("/"):
                if not _handle_chat_command(line, store):
                    break
                continue
            result = session.ask(line)
            print(f"{config.subject_name}> {result.response}")
    except (EOFError, KeyboardInterrupt):
        print()
    finally:
        close = getattr(store, "close", None)
        if callable(close):
            close()
    return 0


def _doctor(home: Path) -> int:
    config_path = _config_store(home).path
    config = _config_store(home).load()
    print(f"Home: {home}")
    print(f"Config: {'ok' if config_path.exists() else 'missing (run init)'}")
    print(f"Provider: {config.provider}")
    print(f"Chat model: {config.model or 'offline echo'}")
    print(f"Embedding model: {config.embedding_model or 'disabled'}")
    try:
        store = _memory_store(home, config)
        store.list_memories(limit=1)
        print("SQLite memory database: ok")
        close = getattr(store, "close", None)
        if callable(close):
            close()
    except Exception as exc:  # noqa: BLE001 - doctor must report, not hide, local failures
        print(f"SQLite memory database: failed ({exc})")
        return 1
    print("Embedding availability is checked lazily; BM25 remains available if Ollama is offline.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    home = resolve_home(args.home)
    try:
        _secure_home(home)
        if args.command == "init":
            return _init(home)
        if args.command == "configure":
            return _configure(home, args)
        if args.command == "chat":
            return _chat(home)
        if args.command == "doctor":
            return _doctor(home)

        config = _config_store(home).load()
        store = _memory_store(home, config)
        try:
            if args.command == "remember":
                _display_record(store.remember(args.text, source_id=args.source_id))
            elif args.command == "search":
                for record in store.search(args.query, limit=args.limit):
                    _display_record(record)
            elif args.command == "memories":
                for record in store.list_memories(limit=100):
                    _display_record(record)
            elif args.command == "update":
                _display_record(store.update(args.memory_id, args.text))
            elif args.command == "forget":
                print("Deleted." if store.forget(args.memory_id) else "Memory not found.")
            return 0
        finally:
            close = getattr(store, "close", None)
            if callable(close):
                close()
    except KeyError as exc:
        print(f"error: memory not found: {exc.args[0]}", file=sys.stderr)
        return 1
    except (TypeError, ValueError, RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
