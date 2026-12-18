from subject_continuity import (
    EchoEngine,
    IdentityKernel,
    SelfState,
    SubjectContextCompiler,
    SubjectPipeline,
)


def test_pipeline_uses_replaceable_engine() -> None:
    pipeline = SubjectPipeline(
        identity=IdentityKernel(
            subject_id="demo",
            name="Aurora",
            relationship_definition="Fictional companion",
            principles=("Keep authorship explicit",),
        ),
        state=SelfState.empty(),
        compiler=SubjectContextCompiler(),
        engine=EchoEngine(),
    )

    result = pipeline.run_turn("Hello")

    assert result.response == "Aurora received: Hello"
    assert result.identity_version == 1
    assert result.state_revision == 1


def test_pipeline_accepts_only_opaque_external_context() -> None:
    class StubContextPort:
        def context_for(self, user_input: str) -> str:
            return "Authorized external context"

    pipeline = SubjectPipeline(
        identity=IdentityKernel(
            subject_id="demo",
            name="Aurora",
            relationship_definition="Fictional companion",
            principles=("Keep authorship explicit",),
        ),
        state=SelfState.empty(),
        compiler=SubjectContextCompiler(),
        engine=EchoEngine(),
        external_context=StubContextPort(),
    )

    assert pipeline.run_turn("Hello").response == "Aurora received: Hello"

