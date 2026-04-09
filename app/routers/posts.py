"""Posts router"""
import uuid
import os
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, desc, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional

from app.database import get_session
from app.Models.models import User, Post, UserRole, likes_table, followers_table
from app.Schemas.schemas import PostCreate, PostUpdate, PostResponse, PostListResponse, UserResponse
from app.auth import get_current_user, get_optional_user_from_token


router = APIRouter(
    prefix="/api/posts",
    tags=["Посты"]
)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_data: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Create a new post"""
    new_post = Post(
        title=post_data.title,
        content=post_data.content,
        image_url=post_data.image_url,
        author_id=current_user.id
    )
    
    db.add(new_post)
    await db.commit()
    await db.refresh(new_post)
    await db.refresh(new_post, ["author"])
    
    return {
        **new_post.__dict__,
        "likes_count": 0,
        "is_liked": False
    }


@router.get("", response_model=PostListResponse)
async def get_posts(
    skip: int = 0,
    limit: int = 10,
    search: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_user_from_token),
    db: AsyncSession = Depends(get_session)
):
    """Get posts feed with search support"""
    if limit > 100:
        limit = 100

    base_query = select(Post)

    if search:
        search_filter = or_(
            Post.title.ilike(f"%{search}%"),
            Post.content.ilike(f"%{search}%")
        )
        base_query = base_query.where(search_filter)

    count_result = await db.execute(base_query)
    total = len(count_result.scalars().all())

    result = await db.execute(
        base_query
        .options(selectinload(Post.author))
        .order_by(desc(Post.created_at))
        .offset(skip)
        .limit(limit)
    )
    posts = result.scalars().all()
    
    if posts:
        post_ids = [post.id for post in posts]
        likes_result = await db.execute(
            select(likes_table.c.post_id)
            .where(likes_table.c.post_id.in_(post_ids))
        )
        likes_by_post = {}
        for row in likes_result:
            post_id = row.post_id
            likes_by_post[post_id] = likes_by_post.get(post_id, 0) + 1

        user_liked_ids = set()
        if current_user:
            user_likes_result = await db.execute(
                select(likes_table.c.post_id)
                .where(
                    likes_table.c.user_id == current_user.id,
                    likes_table.c.post_id.in_(post_ids)
                )
            )
            user_liked_ids = {row.post_id for row in user_likes_result}

        posts_with_likes = []
        for post in posts:
            posts_with_likes.append({
                **post.__dict__,
                "likes_count": likes_by_post.get(post.id, 0),
                "is_liked": post.id in user_liked_ids
            })
    else:
        posts_with_likes = []
    
    return PostListResponse(
        posts=posts_with_likes,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/feed", response_model=PostListResponse)
async def get_following_feed(
    skip: int = 0,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Get feed from followed users"""
    if limit > 100:
        limit = 100

    following_result = await db.execute(
        select(followers_table.c.user_id)
        .where(followers_table.c.follower_id == current_user.id)
    )
    following_ids = [row.user_id for row in following_result]

    if not following_ids:
        return PostListResponse(posts=[], total=0, skip=skip, limit=limit)

    count_result = await db.execute(
        select(Post).where(Post.author_id.in_(following_ids))
    )
    total = len(count_result.scalars().all())

    posts_result = await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .where(Post.author_id.in_(following_ids))
        .order_by(desc(Post.created_at))
        .offset(skip)
        .limit(limit)
    )
    posts = posts_result.scalars().all()

    if posts:
        post_ids = [post.id for post in posts]
        likes_result = await db.execute(
            select(likes_table.c.post_id)
            .where(likes_table.c.post_id.in_(post_ids))
        )
        likes_by_post = {}
        for row in likes_result:
            post_id = row.post_id
            likes_by_post[post_id] = likes_by_post.get(post_id, 0) + 1

        user_liked_ids = set()
        if current_user:
            user_likes_result = await db.execute(
                select(likes_table.c.post_id)
                .where(
                    likes_table.c.user_id == current_user.id,
                    likes_table.c.post_id.in_(post_ids)
                )
            )
            user_liked_ids = {row.post_id for row in user_likes_result}

        posts_with_likes = []
        for post in posts:
            posts_with_likes.append({
                **post.__dict__,
                "likes_count": likes_by_post.get(post.id, 0),
                "is_liked": post.id in user_liked_ids
            })
    else:
        posts_with_likes = []

    return PostListResponse(
        posts=posts_with_likes,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: int,
    current_user: Optional[User] = Depends(get_optional_user_from_token),
    db: AsyncSession = Depends(get_session)
):
    """Get post by ID"""
    result = await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пост с ID {post_id} не найден"
        )

    likes_result = await db.execute(
        select(likes_table).where(likes_table.c.post_id == post_id)
    )
    likes_count = len(likes_result.all())

    is_liked = False
    if current_user:
        liked_result = await db.execute(
            select(likes_table).where(
                likes_table.c.post_id == post_id,
                likes_table.c.user_id == current_user.id
            )
        )
        is_liked = liked_result.first() is not None

    return {
        **post.__dict__,
        "likes_count": likes_count,
        "is_liked": is_liked
    }


@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: int,
    post_data: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Update post (author only)"""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пост с ID {post_id} не найден"
        )
    
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы можете редактировать только свои посты"
        )
    
    if post_data.title is not None:
        post.title = post_data.title
    if post_data.content is not None:
        post.content = post_data.content
    if post_data.image_url is not None:
        post.image_url = post_data.image_url
    
    await db.commit()
    await db.refresh(post)
    await db.refresh(post, ["author"])

    likes_result = await db.execute(
        select(likes_table).where(likes_table.c.post_id == post_id)
    )
    likes_count = len(likes_result.all())

    liked_result = await db.execute(
        select(likes_table).where(
            likes_table.c.post_id == post_id,
            likes_table.c.user_id == current_user.id
        )
    )
    is_liked = liked_result.first() is not None

    return {
        **post.__dict__,
        "likes_count": likes_count,
        "is_liked": is_liked
    }


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Delete post (author or admin only)"""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пост с ID {post_id} не найден"
        )
    
    if post.author_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы можете удалять только свои посты (или быть админом)"
        )
    
    await db.delete(post)
    await db.commit()
    
    return None


@router.post("/{post_id}/image", response_model=PostResponse, status_code=status.HTTP_200_OK)
async def upload_post_image(
    post_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Upload image to post (author only)"""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неподдерживаемый тип файла. Разрешены: JPEG, PNG, GIF, WEBP"
        )

    result = await db.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пост с ID {post_id} не найден"
        )

    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы можете загружать изображение только для своих постов"
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл слишком большой. Максимум: 5 МБ"
        )

    extension = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else "jpg"
    filename = f"post_{post_id}_{uuid.uuid4().hex}.{extension}"
    filepath = f"static/posts/{filename}"

    if post.image_url:
        old_path = post.image_url.lstrip("/")
        if os.path.exists(old_path):
            os.remove(old_path)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(content)

    post.image_url = f"/{filepath}"
    await db.commit()
    await db.refresh(post)
    await db.refresh(post, ["author"])

    likes_result = await db.execute(
        select(likes_table).where(likes_table.c.post_id == post_id)
    )
    likes_count = len(likes_result.all())

    liked_result = await db.execute(
        select(likes_table).where(
            likes_table.c.post_id == post_id,
            likes_table.c.user_id == current_user.id
        )
    )
    is_liked = liked_result.first() is not None

    return {
        **post.__dict__,
        "likes_count": likes_count,
        "is_liked": is_liked
    }


@router.post("/{post_id}/like", status_code=status.HTTP_200_OK)
async def toggle_like(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """Toggle like on post"""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пост с ID {post_id} не найден"
        )
    
    result = await db.execute(
        select(likes_table).where(
            likes_table.c.user_id == current_user.id,
            likes_table.c.post_id == post_id
        )
    )
    existing_like = result.first()
    
    if existing_like:
        await db.execute(
            delete(likes_table).where(
                likes_table.c.user_id == current_user.id,
                likes_table.c.post_id == post_id
            )
        )
        await db.commit()
        liked = False
    else:
        await db.execute(
            likes_table.insert().values(
                user_id=current_user.id,
                post_id=post_id
            )
        )
        await db.commit()
        liked = True
    
    result = await db.execute(
        select(likes_table).where(likes_table.c.post_id == post_id)
    )
    likes_count = len(result.all())
    
    return {
        "liked": liked,
        "likes_count": likes_count
    }


@router.get("/{post_id}/likes", response_model=List[UserResponse])
async def get_post_likes(
    post_id: int,
    db: AsyncSession = Depends(get_session)
):
    """Get list of users who liked the post"""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пост с ID {post_id} не найден"
        )
    
    result = await db.execute(
        select(User)
        .join(likes_table, User.id == likes_table.c.user_id)
        .where(likes_table.c.post_id == post_id)
    )
    users = result.scalars().all()
    
    return users
