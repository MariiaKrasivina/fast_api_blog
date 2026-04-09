"""Users router"""
import uuid
import os
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, delete
from typing import List, Optional

from app.database import get_session
from app.Models.models import User, Post, followers_table, likes_table
from app.Schemas.schemas import UserResponse, UserUpdate, UserProfileResponse, PasswordChange
from app.auth import get_current_user, verify_password, get_password_hash


router = APIRouter(
    prefix="/api/users",
    tags=["Пользователи"]
)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024


@router.get("", response_model=List[UserResponse])
async def search_users(
    search: str,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_session)
):
    """Search users by username or email"""
    if limit > 100:
        limit = 100

    result = await db.execute(
        select(User)
        .where(
            or_(
                User.username.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )
        .offset(skip)
        .limit(limit)
    )
    users = result.scalars().all()
    return users


@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    """Get current user profile"""
    return current_user


@router.post("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Upload user avatar"""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неподдерживаемый тип файла: {file.content_type}. Разрешены: JPEG, PNG, GIF, WEBP"
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Файл слишком большой. Максимум: 5 МБ"
        )

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "jpg"
    filename = f"avatar_{current_user.id}_{uuid.uuid4().hex}.{extension}"
    filepath = f"static/avatars/{filename}"

    if current_user.avatar_url and "default_avatar" not in current_user.avatar_url:
        old_path = current_user.avatar_url.lstrip("/")
        if os.path.exists(old_path):
            os.remove(old_path)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(content)

    current_user.avatar_url = f"/{filepath}"
    await db.commit()
    await db.refresh(current_user)

    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Update user profile (bio only)"""
    if user_data.bio is not None:
        current_user.bio = user_data.bio

    await db.commit()
    await db.refresh(current_user)

    return current_user


@router.patch("/me/password", status_code=status.HTTP_200_OK)
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Change user password"""
    if not verify_password(password_data.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный текущий пароль"
        )

    current_user.hashed_password = get_password_hash(password_data.new_password)
    await db.commit()

    return {"message": "Пароль успешно изменён"}


@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Delete user account and all related data"""
    if current_user.avatar_url and "default_avatar" not in current_user.avatar_url:
        avatar_path = current_user.avatar_url.lstrip("/")
        if os.path.exists(avatar_path):
            os.remove(avatar_path)

    await db.execute(
        delete(followers_table).where(
            or_(
                followers_table.c.user_id == current_user.id,
                followers_table.c.follower_id == current_user.id
            )
        )
    )

    await db.execute(
        delete(likes_table).where(
            likes_table.c.user_id == current_user.id
        )
    )

    user_post_ids = select(Post.id).where(Post.author_id == current_user.id)
    await db.execute(
        delete(likes_table).where(
            likes_table.c.post_id.in_(user_post_ids)
        )
    )

    await db.delete(current_user)
    await db.commit()

    return {"message": "Аккаунт успешно удалён"}


@router.get("/{user_id}", response_model=UserProfileResponse)
async def get_user_profile(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Get user public profile"""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )

    posts_result = await db.execute(
        select(Post).where(Post.author_id == user_id)
    )
    posts_count = len(posts_result.scalars().all())

    followers_result = await db.execute(
        select(followers_table).where(followers_table.c.user_id == user_id)
    )
    followers_count = len(followers_result.all())

    following_result = await db.execute(
        select(followers_table).where(followers_table.c.follower_id == user_id)
    )
    following_count = len(following_result.all())

    is_following_result = await db.execute(
        select(followers_table).where(
            followers_table.c.user_id == user_id,
            followers_table.c.follower_id == current_user.id
        )
    )
    is_following = is_following_result.first() is not None

    return UserProfileResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        avatar_url=user.avatar_url,
        bio=user.bio,
        created_at=user.created_at,
        posts_count=posts_count,
        followers_count=followers_count,
        following_count=following_count,
        is_following=is_following
    )


@router.post("/{user_id}/follow", status_code=status.HTTP_200_OK)
async def follow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Follow a user"""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя подписаться на самого себя"
        )
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    target_user = result.scalar_one_or_none()
    
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )
    
    result = await db.execute(
        select(followers_table).where(
            followers_table.c.user_id == user_id,
            followers_table.c.follower_id == current_user.id
        )
    )
    existing = result.first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Вы уже подписаны на {target_user.username}"
        )
    
    await db.execute(
        followers_table.insert().values(
            user_id=user_id,
            follower_id=current_user.id
        )
    )
    await db.commit()
    
    result = await db.execute(
        select(followers_table).where(followers_table.c.user_id == user_id)
    )
    followers_count = len(result.all())
    
    return {
        "message": f"Вы подписались на {target_user.username}",
        "followers_count": followers_count
    }


@router.delete("/{user_id}/follow", status_code=status.HTTP_200_OK)
async def unfollow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Unfollow a user"""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    target_user = result.scalar_one_or_none()
    
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )
    
    result = await db.execute(
        select(followers_table).where(
            followers_table.c.user_id == user_id,
            followers_table.c.follower_id == current_user.id
        )
    )
    existing = result.first()
    
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Вы не подписаны на {target_user.username}"
        )
    
    await db.execute(
        followers_table.delete().where(
            followers_table.c.user_id == user_id,
            followers_table.c.follower_id == current_user.id
        )
    )
    await db.commit()
    
    result = await db.execute(
        select(followers_table).where(followers_table.c.user_id == user_id)
    )
    followers_count = len(result.all())
    
    return {
        "message": f"Вы отписались от {target_user.username}",
        "followers_count": followers_count
    }


@router.get("/{user_id}/followers", response_model=List[UserResponse])
async def get_followers(
    user_id: int,
    db: AsyncSession = Depends(get_session)
):
    """Get user followers list"""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )
    
    result = await db.execute(
        select(User)
        .join(followers_table, User.id == followers_table.c.follower_id)
        .where(followers_table.c.user_id == user_id)
    )
    followers = result.scalars().all()
    
    return followers


@router.get("/{user_id}/following", response_model=List[UserResponse])
async def get_following(
    user_id: int,
    db: AsyncSession = Depends(get_session)
):
    """Get user following list"""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID {user_id} не найден"
        )
    
    result = await db.execute(
        select(User)
        .join(followers_table, User.id == followers_table.c.user_id)
        .where(followers_table.c.follower_id == user_id)
    )
    following = result.scalars().all()
    
    return following
