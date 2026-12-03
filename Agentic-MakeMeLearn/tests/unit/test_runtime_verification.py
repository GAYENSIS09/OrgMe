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
