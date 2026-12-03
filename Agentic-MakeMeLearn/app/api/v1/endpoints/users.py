"""User registration endpoint.

Registration creates the local record and its default profile/preferences. It
is intentionally unauthenticated so a brand-new user can be bootstrapped; it
does not issue a token. Learners normally sign in through OIDC instead.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.dependencies import get_registration_service
from app.schemas.profile import UserRead, UserRegister
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegister, service: UserService = Depends(get_registration_service)
) -> UserRead:
    user = await service.register(payload)
    return UserRead.model_validate(user)
