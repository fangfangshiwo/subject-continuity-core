"""Public governance rules for identity changes and authorship labeling."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Authorship, ChangeProposal, IdentityKernel


@dataclass(frozen=True)
class ChangeDecision:
    allowed: bool
    reasons: tuple[str, ...] = ()


class ChangeGovernance:
    def evaluate(
        self, proposal: ChangeProposal, identity: IdentityKernel
    ) -> ChangeDecision:
        reasons: list[str] = []
        if proposal.target in identity.protected_fields and proposal.authorship not in {
            Authorship.USER,
            Authorship.SUBJECT,
        }:
            reasons.append("External authorship cannot directly change a protected field")
        if proposal.authorship is Authorship.SUBJECT and proposal.source.startswith(
            ("model:", "system:")
        ):
            reasons.append("External-origin change cannot be labeled as subject-authored")
        return ChangeDecision(allowed=not reasons, reasons=tuple(reasons))

