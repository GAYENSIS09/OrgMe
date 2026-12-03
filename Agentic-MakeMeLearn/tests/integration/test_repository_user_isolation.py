from __future__ import annotations

from uuid import uuid4

import pytest

from app.core.exceptions import PermissionDeniedError
from app.db.enums import GoalDomain
from app.db.models.user import User
from app.repositories.goal_repository import GoalRepository
from app.repositories.user_repository import UserRepository


async def test_goal_repository_never_crosses_user_boundaries(session, user):
    other = await UserRepository(session).add(
        User(email=f"other-{uuid4().hex}@example.test")
    )
    await session.commit()

    own_repo = GoalRepository(session, user.id)
    goal = await own_repo.add(
        own_repo.new(domain=GoalDomain.LEARNING, title="Learn Python")
    )
    await session.flush()

    other_repo = GoalRepository(session, other.id)
    assert await other_repo.get(goal.id) is None
    assert await other_repo.list() == []
    assert await other_repo.list_by_domain(GoalDomain.LEARNING) == []

    with pytest.raises(PermissionDeniedError):
        other_repo.new(user_id=user.id, title="Forbidden")
    with pytest.raises(PermissionDeniedError):
        await other_repo.add(goal)
