from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.agents.runtime.interrupts import resume_decisions
from app.agents.runtime.resume import build_resume_command
from app.agents.runtime.runner import AgentRequest, AgentRuntime
from app.core.exceptions import VerificationError
from app.db.enums import ApprovalStatus, GoalDomain, MessageRole, RunStatus
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.roadmap_repository import RoadmapRepository


class ScriptedModel(FakeMessagesListChatModel):
    """Fake chat model that can emit scripted tool calls."""

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        return self


def _design_json() -> str:
    return json.dumps(
        {
            "title": "Parcours Python",
            "summary": "Parcours validé par le modèle.",
            "modules": [
                {
                    "title": "Module 1",
                    "objectives": ["Objectif"],
                    "prerequisites": [],
                    "activities": [
                        {
                            "title": "Activité 1",
                            "activity_type": "reading",
                            "estimated_minutes": 30,
                            "objectives": ["Lire"],
                            "strategy_tags": [],
                            "resource_id": None,
                        },
                        {
                            "title": "Activité 2",
                            "activity_type": "practice",
                            "estimated_minutes": 30,
                            "objectives": ["Pratiquer"],
                            "strategy_tags": [],
                            "resource_id": None,
                        },
                    ],
                }
            ],
        },
        ensure_ascii=False,
    )


async def test_chat_run_persists_messages_and_succeeds(session, user, storage, checkpoint_saver):
    thread_id = f"runtime-{uuid4().hex}"
    model = ScriptedModel(responses=[AIMessage(content="Bonjour depuis l'agent.")])
    runtime = AgentRuntime(
        session, user.id, storage, model=model, checkpointer=checkpoint_saver
    )

    outcome = await runtime.run(AgentRequest(thread_id=thread_id, message="Salut"))

    assert outcome.status == RunStatus.SUCCEEDED
    assert outcome.answer == "Bonjour depuis l'agent."

    conversations = ConversationRepository(session, user.id)
    conversation = await conversations.get_by_thread(thread_id)
    assert conversation is not None
    messages = await conversations.list_messages(conversation)
    assert [message.content for message in messages] == [
        "Salut",
        "Bonjour depuis l'agent.",
    ]


async def test_recent_conversation_messages_returns_latest_in_chronological_order(
    session, user
):
    conversations = ConversationRepository(session, user.id)
    conversation = await conversations.ensure("runtime-recent")
    await conversations.add_message(conversation, "Ancien message")
    await conversations.add_message(conversation, "Message récent")
    await session.commit()

    messages = await conversations.list_recent_messages(conversation, limit=1)

    assert [message.content for message in messages] == ["Message récent"]


@pytest.mark.parametrize(
    ("checkpoint_values", "expected_messages"),
    [
        (
            {},
            [
                ("user", "Question précédente"),
                ("assistant", "Réponse précédente"),
                ("user", "On continue"),
            ],
        ),
        (
            {"messages": [AIMessage(content="Déjà dans le checkpoint")]},
            [("user", "On continue")],
        ),
    ],
)
async def test_chat_run_restores_history_only_when_checkpoint_is_missing(
    session,
    user,
    storage,
    checkpoint_saver,
    monkeypatch,
    checkpoint_values,
    expected_messages,
):
    conversations = ConversationRepository(session, user.id)
    thread_id = f"runtime-restore-{uuid4().hex}"
    conversation = await conversations.ensure(thread_id)
    await conversations.add_message(
        conversation, "Question précédente", role=MessageRole.USER
    )
    await conversations.add_message(
        conversation, "Réponse précédente", role=MessageRole.ASSISTANT
    )
    await session.commit()

    class CapturingAgent:
        def __init__(self):
            self.received_messages = []

        async def aget_state(self, config):
            return SimpleNamespace(values=checkpoint_values)

        async def ainvoke(self, payload, config):
            self.received_messages = [
                (message["role"], message["content"])
                for message in payload["messages"]
            ]
            return {"messages": [AIMessage(content="Reprise du fil.")]}

    agent = CapturingAgent()
    runtime = AgentRuntime(
        session, user.id, storage, model=ScriptedModel(responses=[]), checkpointer=checkpoint_saver
    )
    monkeypatch.setattr(runtime, "_build", lambda *_args: agent)

    await runtime.run(
        AgentRequest(thread_id=thread_id, message="On continue")
    )

    assert agent.received_messages == expected_messages


async def test_requested_roadmap_executes_without_an_approval_interrupt(session, user, storage, checkpoint_saver):
    goals = GoalRepository(session, user.id)
    goal = await goals.add(
        goals.new(
            domain=GoalDomain.LEARNING,
            title="Apprendre Python",
            priority=5,
        )
    )
    await session.commit()

    model = ScriptedModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "generate_roadmap",
                        "args": {"goal_id": goal.id},
                        "id": "hitl-1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content=_design_json()),
            AIMessage(content="Roadmap créée après validation."),
        ]
    )
    runtime = AgentRuntime(
        session, user.id, storage, model=model, checkpointer=checkpoint_saver
    )

    outcome = await runtime.run(
        AgentRequest(
            thread_id=f"runtime-hitl-{uuid4().hex}",
            message="Crée un parcours Python",
            agent_name="learning_designer",
        )
    )
    assert outcome.status == RunStatus.SUCCEEDED
    assert outcome.approvals == []
    assert outcome.answer == "Roadmap créée après validation."
    roadmaps = await RoadmapRepository(session, user.id).list_for_goal(goal.id)
    assert len(roadmaps) == 1


async def test_assistant_can_leave_a_cancelled_roadmap_request_unexecuted(session, user, storage, checkpoint_saver):
    goals = GoalRepository(session, user.id)
    goal = await goals.add(
        goals.new(domain=GoalDomain.HABIT, title="Méditer chaque jour", priority=3)
    )
    await session.commit()

    model = ScriptedModel(
        responses=[AIMessage(content="Action annulée, je ne crée pas le parcours.")]
    )
    runtime = AgentRuntime(
        session, user.id, storage, model=model, checkpointer=checkpoint_saver
    )
    outcome = await runtime.run(
        AgentRequest(
            thread_id=f"runtime-reject-{uuid4().hex}",
            message="Annule ce parcours",
            agent_name="learning_designer",
        )
    )
    assert outcome.status == RunStatus.SUCCEEDED
    assert outcome.approvals == []
    assert await RoadmapRepository(session, user.id).list_for_goal(goal.id) == []


async def test_unverified_action_claim_gets_one_corrective_retry(
    session, user, storage, checkpoint_saver
) -> None:
    model = ScriptedModel(
        responses=[
            AIMessage(content="C'est fait : j'ai déplacé la séance et modifié ton planning."),
            AIMessage(
                content="Je n'ai pas modifié le planning : aucun outil n'a été exécuté."
            ),
        ]
    )
    runtime = AgentRuntime(
        session, user.id, storage, model=model, checkpointer=checkpoint_saver
    )

    outcome = await runtime.run(
        AgentRequest(
            thread_id=f"runtime-unverified-{uuid4().hex}",
            message="Déplace la séance",
        )
    )

    assert outcome.status == RunStatus.SUCCEEDED
    assert "pas modifié" in (outcome.answer or "")


async def test_persistent_unverified_action_claim_fails_the_run(
    session, user, storage, checkpoint_saver
) -> None:
    claim = AIMessage(content="C'est fait : j'ai déplacé la séance.")
    model = ScriptedModel(responses=[claim, claim])
    runtime = AgentRuntime(
        session, user.id, storage, model=model, checkpointer=checkpoint_saver
    )

    with pytest.raises(VerificationError):
        await runtime.run(
            AgentRequest(
                thread_id=f"runtime-unverified-{uuid4().hex}",
                message="Déplace la séance",
            )
        )

    runs = await runtime.runs.list(limit=10)
    assert runs
    assert runs[0].status == RunStatus.FAILED
    assert "preuve d'exécution" in (runs[0].error or "")


def _interrupt(interrupt_id: str) -> SimpleNamespace:
    return SimpleNamespace(id=interrupt_id, value={})


def _approval(**overrides) -> SimpleNamespace:
    values = {
        "status": ApprovalStatus.PENDING,
        "created_at": datetime.now(UTC),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_missing_decision_is_rejected() -> None:
    payload = resume_decisions([_interrupt("interrupt-1")], [])

    assert len(payload["decisions"]) == 1
    assert payload["decisions"][0]["type"] == "reject"


def test_pending_unknown_and_expired_decisions_are_rejected() -> None:
    now = datetime.now(UTC)
    interrupts = [_interrupt(f"interrupt-{index}") for index in range(3)]
    approvals = [
        _approval(status=ApprovalStatus.PENDING),
        _approval(status="not-a-decision"),
        _approval(
            status=ApprovalStatus.APPROVED,
            expires_at=now - timedelta(minutes=1),
        ),
    ]

    decisions = resume_decisions(interrupts, approvals)["decisions"]

    assert [decision["type"] for decision in decisions] == ["reject"] * 3


def test_only_explicit_approval_is_approved() -> None:
    decisions = resume_decisions(
        [_interrupt("interrupt-1")],
        [_approval(status=ApprovalStatus.APPROVED)],
    )["decisions"]

    assert decisions == [{"type": "approve"}]


def test_resume_command_fails_closed_for_missing_and_pending() -> None:
    pending = {
        "interrupts": [
            {"interrupt_id": "interrupt-1"},
            {"interrupt_id": "interrupt-2"},
        ]
    }

    no_decisions = build_resume_command(pending, [])
    assert no_decisions.resume is not None
    assert [item["type"] for item in no_decisions.resume["decisions"]] == [
        "reject",
        "reject",
    ]

    pending_only = build_resume_command(
        pending, [_approval(status=ApprovalStatus.PENDING)]
    )
    assert pending_only.resume is not None
    assert [item["type"] for item in pending_only.resume["decisions"]] == [
        "reject",
        "reject",
    ]

