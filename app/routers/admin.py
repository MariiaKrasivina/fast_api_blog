"""Admin router"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.database import get_session
from app.auth import get_admin_user
from app.Models.models import User
from app.Schemas.schemas import UserResponse


router = APIRouter(
    prefix="/admin/users",
    tags=["Admin"]  
)


@router.patch("/{user_id}/block", response_model=UserResponse)
async def block_user(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_session)
):
    """Block user (admin only)"""
    
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы не можете заблокировать сами себя"
        )
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )
    
    if user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Пользователь {user.username} уже заблокирован"
        )
    
    user.is_blocked = True
    await db.commit()
    await db.refresh(user)
    
    return user


@router.patch("/{user_id}/unblock", response_model=UserResponse)
async def unblock_user(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_session)
):
    """Unblock user (admin only)"""
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )
    
    if not user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Пользователь {user.username} не был заблокирован"
        )
    
    user.is_blocked = False
    await db.commit()
    await db.refresh(user)
    
    return user


@router.get("", response_model=List[UserResponse])
async def get_all_users(
    skip: int = 0,
    limit: int = 50,
    blocked_only: Optional[bool] = None,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_session)
):
    """Get all users (admin only)"""
    
    query = select(User)
    
    if blocked_only is not None:
        query = query.where(User.is_blocked == blocked_only)
    
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    users = result.scalars().all()
    
    return users
