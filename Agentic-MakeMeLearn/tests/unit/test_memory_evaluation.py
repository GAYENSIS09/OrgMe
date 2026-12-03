"""Long-term memory and evaluation are backed by persisted user-owned rows."""

from __future__ import annotations

from uuid import uuid4

from app.core.exceptions import NotFoundError
from app.db.models.user import User
from app.repositories.run_repository import RunRepository
from app.repositories.user_repository import UserRepository
from app.schemas.memory import MemoryCreate
from app.services.evaluation_service import EvaluationService
from app.services.memory_service import MemoryService


async def test_memory_add_search_and_delete(session, user) -> None:
    service = MemoryService(session, user.id)
    created = await service.add(
        MemoryCreate(
            kind="preference",
            content="Préfère des séances courtes le soir",
            tags=["scheduling", "soir"],
        )
    )
    assert created.user_id == user.id

    found = await service.search("séances courtes")
    assert [item.id for item in found] == [created.id]
    assert "Préfère" in await service.context()

    await service.delete(created.id)
    try:
        await service.delete(created.id)
    except NotFoundError:
        pass
    else:
        raise AssertionError("Memory deletion must be idempotent-safe")


async def test_memory_is_scoped_to_its_owner(session, user) -> None:
    other = await UserRepository(session).add(
        User(email=f"other-{uuid4().hex}@example.test", full_name="Other User")
    )
    await session.commit()
    await MemoryService(session, user.id).add(MemoryCreate(content="Souvenir privé"))
    assert await MemoryService(session, other.id).list() == []
    assert await MemoryService(session, other.id).search("privé") == []
    assert any(
        "privé" in item.content
        for item in await MemoryService(session, user.id).list()
    )


async def test_evaluation_reports_honest_empty_state(session, user) -> None:
    report = await EvaluationService(session, user.id).report()
    assert report.runs_total == 0
    assert report.quality_score == 0.0
    assert report.grounding_rate == 0.0


async def test_evaluation_uses_persisted_run_status(session, user) -> None:
    runs = RunRepository(session, user.id)
    succeeded = await runs.create(
        agent_name="general", conversation_id=None, input_data={}
    )
    await runs.finish(succeeded, output={"answer": "Bonjour"})
    await session.commit()

    report = await EvaluationService(session, user.id).report()
    assert report.runs_total == 1
    assert report.runs_by_status["succeeded"] == 1
    assert report.quality_score == 80.0  # aucune décision HITL à trancher
