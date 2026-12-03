"""Grounding checks for assistant answers that claim side effects.

A run must not be reported as successful only because the model says so. Tools
that mutate user data record verified evidence in an :class:`EvidenceLedger`;
the runtime compares that evidence with the final answer before finishing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.core.exceptions import VerificationError

_ACTION_VERBS = (
    "créé",
    "créée",
    "créés",
    "créées",
    "généré",
    "générée",
    "planifié",
    "planifiée",
    "déplacé",
    "déplacée",
    "modifié",
    "modifiée",
    "supprimé",
    "supprimée",
    "confirmé",
    "confirmée",
    "ajouté",
    "ajoutée",
    "envoyé",
    "envoyée",
    "programmé",
    "programmée",
    "effectué",
    "effectuée",
    "fait",
    "faite",
    "mémorisé",
    "mémorisée",
    "retenu",
    "retenue",
    "enregistré",
    "enregistrée",
)

_CLAIM_RE = re.compile(
    r"\b(" + "|".join(re.escape(verb) for verb in _ACTION_VERBS) + r")\b",
    re.IGNORECASE,
)
_NEGATION_RE = re.compile(
    r"\b(pas|non|jamais|annul\w*|refus\w*|échou\w*|impossible|pending|waiting)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ToolEvidence:
    """A mutation whose resulting row was re-read after the tool returned."""

    tool_name: str
    resource_type: str
    resource_id: str


@dataclass
class EvidenceLedger:
    """In-process list of verified mutations for one agent run."""

    entries: list[ToolEvidence] = field(default_factory=list)

    def add(self, tool_name: str, resource_type: str, resource_id: str) -> None:
        self.entries.append(
            ToolEvidence(
                tool_name=tool_name,
                resource_type=resource_type,
                resource_id=resource_id,
            )
        )

    def has(self, tool_name: str) -> bool:
        return any(entry.tool_name == tool_name for entry in self.entries)

    def as_dicts(self) -> list[dict[str, str]]:
        return [
            {
                "tool_name": entry.tool_name,
                "resource_type": entry.resource_type,
                "resource_id": entry.resource_id,
            }
            for entry in self.entries
        ]


def verify_answer(answer: str | None, evidence: EvidenceLedger) -> None:
    """Reject past-tense action claims that have no verified tool evidence.

    The check is intentionally conservative: explicit negations and cancelled
    or refused actions are allowed without evidence, while an unqualified claim
    such as "j'ai déplacé la séance" requires at least one verified mutation.
    """

    if not answer:
        return
    if not _CLAIM_RE.search(answer):
        return
    if _NEGATION_RE.search(answer):
        return
    if evidence.entries:
        return
    raise VerificationError(
        "L'assistant affirme une action sans preuve d'exécution vérifiée.",
        details={"answer": answer},
    )


__all__ = ["EvidenceLedger", "ToolEvidence", "verify_answer"]
