"""Replaceable cognitive-engine boundary."""

from __future__ import annotations

from typing import Protocol


class CognitiveEngine(Protocol):
    def generate(self, *, system_context: str, user_input: str) -> str:
        """Generate one response without authority to mutate identity or state."""


class EchoEngine:
    """Deterministic offline engine for tests and examples."""

    def generate(self, *, system_context: str, user_input: str) -> str:
        name = "Subject"
        for line in system_context.splitlines():
            if line.startswith("Name: "):
                name = line.removeprefix("Name: ")
                break
        return f"{name} received: {user_input}"

