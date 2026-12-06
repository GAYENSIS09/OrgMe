"""Grounding checks and live-run event fan-out."""

from __future__ import annotations

import asyncio

import pytest

from app.agents.runtime.events import RunEventBus
from app.agents.runtime.verification import EvidenceLedger, verify_answer
from app.core.exceptions import VerificationError


def test_unverified_action_claim_is_rejected() -> None:
    ledger = EvidenceLedger()
    with pytest.raises(VerificationError):
        verify_answer("C'est fait : j'ai déplacé la séance.", ledger)


def test_verified_action_claim_is_allowed() -> None:
    ledger = EvidenceLedger()
    ledger.add("schedule_roadmap", "schedule_revision", "revision-1")
    verify_answer("J'ai déplacé la séance.", ledger)


def test_negated_claim_does_not_require_evidence() -> None:
    verify_answer("Je n'ai pas modifié ton emploi du temps.", EvidenceLedger())
    verify_answer("Je n'ai rien modifié.", EvidenceLedger())


def test_negation_is_scoped_to_its_own_sentence() -> None:
    """A negation elsewhere must not excuse an unverified claim."""

    answer = (
        "Je n'ai pas encore touché aux ressources. "
        "En revanche, j'ai planifié toutes tes séances sur trois semaines."
    )
    with pytest.raises(VerificationError):
        verify_answer(answer, EvidenceLedger())


def test_preservation_claim_requires_scheduling_evidence() -> None:
    answer = (
        "Vos séances de sport et de rédaction du journal restent inchangées."
    )
    with pytest.raises(VerificationError):
        verify_answer(answer, EvidenceLedger())

    ledger = EvidenceLedger()
    ledger.add("create_event", "calendar_event", "event-1")
    verify_answer(answer, ledger)


def test_unrelated_mutation_does_not_vouch_for_scheduling() -> None:
    ledger = EvidenceLedger()
    ledger.add("remember", "memory_entry", "memory-1")
    with pytest.raises(VerificationError):
        verify_answer("J'ai planifié tes séances.", ledger)


def test_explanatory_prose_is_not_a_side_effect_claim() -> None:
    verify_answer("Les transformers ont été créés en 2017.", EvidenceLedger())


async def test_event_bus_streams_and_closes_on_terminal_event() -> None:
    bus = RunEventBus(keepalive_seconds=1)
    queue = bus.subscribe("run-1")
    await bus.publish("run-1", "started", agent="general")
    await bus.publish("run-1", "succeeded", answer="Bonjour")
    first = queue.get_nowait()
    second = queue.get_nowait()
    end = queue.get_nowait()
    assert first.type == "started"
    assert second.type == "succeeded"
    assert end.type == "__end__"
    assert "Bonjour" in second.sse()

    late = bus.subscribe("run-1")
    assert late.get_nowait().type == "__end__"
    bus.unsubscribe("run-1", queue)
    bus.unsubscribe("run-1", late)


async def test_event_bus_cancels_registered_task() -> None:
    bus = RunEventBus()
    started = asyncio.Event()

    async def forever() -> None:
        started.set()
        await asyncio.sleep(60)

    task = asyncio.create_task(forever())
    await started.wait()
    bus.register_task("run-2", task)
    assert bus.cancel_task("run-2") is True
    with pytest.raises(asyncio.CancelledError):
        await task
