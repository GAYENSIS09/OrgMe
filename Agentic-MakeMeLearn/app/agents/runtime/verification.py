"""Grounding checks for assistant answers that claim side effects.

A run must not be reported as successful only because the model says so. Tools
that mutate user data record verified evidence in an :class:`EvidenceLedger`;
the runtime compares that evidence with the final answer before finishing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.core.exceptions import VerificationError

# Stems are matched with a trailing ``\w*`` so plurals and feminines are
# covered ("planifié", "planifiées", "préservés", ...).
_ACTION_STEMS = (
    "créé",
    "généré",
    "planifié",
    "déplacé",
    "modifié",
    "supprimé",
    "confirmé",
    "ajouté",
    "envoyé",
    "programmé",
    "effectué",
    "fait",
    "mémorisé",
    "retenu",
    "enregistré",
    "préservé",
    "maintenu",
    "conservé",
    "inscrit",
    "annulé",
    "effacé",
)
_CLAIM_RE = re.compile(
    r"\b(?:" + "|".join(f"{stem}\\w*" for stem in _ACTION_STEMS) + r")\b",
    re.IGNORECASE,
)
_FIRST_PERSON_RE = re.compile(
    r"\b(j'ai|j’ai|je viens de|nous avons|on a)\b", re.IGNORECASE
)
_NEGATION_RE = re.compile(
    r"\b(pas|non|jamais|aucun\w*|rien|refus\w*|échou\w*|impossible|pending|waiting)\b",
    re.IGNORECASE,
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass(frozen=True)
class _SideEffectRule:
    """A domain claim that requires one of the listed tool mutations."""

    domain: re.Pattern[str]
    claim: re.Pattern[str]
    tools: frozenset[str]


_SIDE_EFFECT_RULES = (
    _SideEffectRule(
        domain=re.compile(
            r"(séance|planning|calendrier|créneau|agenda|emploi du temps)",
            re.IGNORECASE,
        ),
        claim=re.compile(
            r"(planifi\w*|déplac\w*|programm\w*|inscrit\w*|préserv\w*|maintenu\w*|inchang\w*)",
            re.IGNORECASE,
        ),
        tools=frozenset({"schedule_roadmap", "create_event"}),
    ),
    _SideEffectRule(
        domain=re.compile(r"(parcours|roadmap)", re.IGNORECASE),
        claim=re.compile(r"(génér\w*|créé\w*)", re.IGNORECASE),
        tools=frozenset({"generate_roadmap"}),
    ),
    _SideEffectRule(
        domain=re.compile(
            r"(planification|séance|événement|calendrier)", re.IGNORECASE
        ),
        claim=re.compile(r"(supprim\w*|annul\w*|effac\w*)", re.IGNORECASE),
        tools=frozenset({"cancel_event", "reset_schedule"}),
    ),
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

    Checks are scoped per sentence: a negation only excuses the claim it
    belongs to, not every claim in a long answer. Claims about the planning,
    the roadmap or a deletion must be backed by the matching tool, so a
    ``remember`` mutation cannot vouch for a scheduling statement.
    """

    if not answer:
        return
    available = {entry.tool_name for entry in evidence.entries}
    for sentence in _SENTENCE_SPLIT_RE.split(answer):
        if not sentence.strip() or _NEGATION_RE.search(sentence):
            continue

        matched_rule = False
        for rule in _SIDE_EFFECT_RULES:
            if rule.domain.search(sentence) and rule.claim.search(sentence):
                matched_rule = True
                if not rule.tools & available:
                    raise VerificationError(
                        "L'assistant affirme une action sans preuve d'exécution vérifiée.",
                        details={"sentence": sentence[:500]},
                    )

        # Fallback for first-person claims outside a known domain: any
        # verified mutation is enough. Third-person prose ("les transformers
        # ont été créés en 2017") is explanatory, not a side-effect claim.
        if (
            not matched_rule
            and not evidence.entries
            and _CLAIM_RE.search(sentence)
            and _FIRST_PERSON_RE.search(sentence)
        ):
            raise VerificationError(
                "L'assistant affirme une action sans preuve d'exécution vérifiée.",
                details={"sentence": sentence[:500]},
            )


__all__ = ["EvidenceLedger", "ToolEvidence", "verify_answer"]
