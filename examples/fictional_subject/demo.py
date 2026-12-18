"""Offline demonstration using a fictional identity and no memory implementation."""

from __future__ import annotations

import json
from pathlib import Path

from subject_continuity import (
    EchoEngine,
    IdentityKernel,
    SelfState,
    SubjectContextCompiler,
    SubjectPipeline,
)


HERE = Path(__file__).parent


def main() -> None:
    identity = IdentityKernel.from_dict(json.loads((HERE / "identity.json").read_text()))
    state = SelfState(
        focus="Testing identity continuity across replaceable engines",
        goals=("Keep changes attributable",),
    )
    pipeline = SubjectPipeline(
        identity=identity,
        state=state,
        compiler=SubjectContextCompiler(),
        engine=EchoEngine(),
    )
    print(pipeline.run_turn("What principle guides this architecture?").response)


if __name__ == "__main__":
    main()

