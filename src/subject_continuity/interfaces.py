"""Opaque integration ports; implementations remain outside the public core."""

from __future__ import annotations

from typing import Protocol


class ExternalContextPort(Protocol):
    """Return already-authorized context without exposing its storage implementation."""

    def context_for(self, user_input: str) -> str:
        """Return an opaque, pre-authorized context fragment."""

