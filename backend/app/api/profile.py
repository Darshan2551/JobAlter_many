"""
User Profile API Router.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import UserProfile
from app.schemas import UserProfileOut, UserProfileUpdate
from app.config import settings

router = APIRouter(prefix="/api/profile", tags=["profile"])


async def get_or_create_profile(db: AsyncSession) -> UserProfile:
    result = await db.execute(select(UserProfile))
    profile = result.scalars().first()
    if not profile:
        profile = UserProfile(
            name=settings.USER_NAME,
            location=settings.USER_LOCATION,
            preferred_roles=settings.user_preferred_roles_list,
            skills=settings.user_skills_list,
        )
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    return profile


@router.get("", response_model=UserProfileOut)
async def get_profile(db: AsyncSession = Depends(get_db)):
    return await get_or_create_profile(db)


@router.put("", response_model=UserProfileOut)
async def update_profile(
    body: UserProfileUpdate,
    db: AsyncSession = Depends(get_db),
):
    profile = await get_or_create_profile(db)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(profile, field, value)
    await db.commit()
    await db.refresh(profile)
    return profile
