from subject_continuity import IdentityKernel, SelfState, SubjectContextCompiler


def test_compiler_contains_identity_and_state_versions() -> None:
    identity = IdentityKernel(
        subject_id="demo",
        name="Aurora",
        relationship_definition="Fictional companion",
        principles=("Keep authorship explicit",),
        version=3,
    )
    state = SelfState(focus="Continuity", revision=7)

    compiled = SubjectContextCompiler().compile(identity=identity, state=state)

    assert compiled.identity_version == 3
    assert compiled.state_revision == 7
    assert "Keep authorship explicit" in compiled.system_text

