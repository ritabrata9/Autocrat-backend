from sqlalchemy.orm import Session, joinedload
from app.db.database import get_db
from app.core import oauth2
from app.db import models
# from app.db.redis import redis_client
from app.cache.redis_manager import RedisManager
from app.schemas import PostCreate, PostResponse
from typing import List, Optional
from fastapi import HTTPException, Depends, APIRouter
import json, redis

router = APIRouter(
    prefix="/posts",
    tags=['Posts']
)

redis_manager = RedisManager()

#! GET /posts — returns all posts of a particular user
# Depends(get_db) injects a database session for this request
# List[PostResponse] tells FastAPI to serialize each result using PostResponse
# @router.get("/", response_model=List[PostResponse])
# def get_posts(db: Session = Depends(get_db), limit: int = 10, search: Optional[str] = ""):

#     # SQL executed:
#     # SELECT p.*, u.*
#     # FROM posts p
#     # LEFT JOIN users u
#     # ON p.user_id = u.id;

#     query = db.query(models.Post).options(joinedload(models.Post.user))
#     if search:
#         query = query.filter(models.Post.title.ilike(f"%{search}%"))
#     posts = query.order_by(models.Post.created_at.desc()).limit(limit).all()

    # return posts


@router.get("/", response_model=List[PostResponse])
def get_posts(db: Session = Depends(get_db)):

    # 1. Check distributed Redis cache
    try:
        cached_posts = redis_manager.get("posts:all")

        if cached_posts:
            return json.loads(cached_posts)

    except redis.exceptions.RedisError as e:
        print(f"Redis GET error: {e}")

    # 2. Fetch from PostgreSQL
    posts = db.query(models.Post).options(
        joinedload(models.Post.user)
    ).order_by(
        models.Post.created_at.desc()
    ).all()

    # 3. Convert to Pydantic objects
    result = [
        PostResponse.model_validate(post)
        for post in posts
    ]

    # 4. Store in distributed Redis cache
    try:
        redis_manager.set(
            "posts:all",
            json.dumps([
                post.model_dump(mode="json")
                for post in result
            ]),
            ex=60
        )

    except redis.exceptions.RedisError as e:
        print(f"Redis SET error: {e}")

    return result



#! POST /posts — CREATES a new post from the request body
@router.post("/", status_code=201, response_model=PostResponse)
def create_post(post: PostCreate, db: Session = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    
    # unpack the Pydantic model into the SQLAlchemy model using **post.model_dump()
    # equivalent to: Post(title=post.title, content=post.content, published=post.published)

    new_post = models.Post(
        **post.model_dump(),
        user_id=current_user.id
    )

    db.add(new_post)      # stage the insert
    db.commit()           # write to the database
    db.refresh(new_post)  # fetch the saved row back (needed to get the auto-generated id and created_at)
    redis_manager.get_client("posts:all").delete("posts:all")
    return new_post


#! PUT /posts/{id} — overwrites all fields of an existing post
@router.put("/{id}", response_model=PostResponse)
def update_post(id: int, post: PostCreate, db: Session = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    query = db.query(models.Post).filter(models.Post.id == id)
    existing_post = query.first()

    if not existing_post:  # check if the row exists before updating
        raise HTTPException(status_code=404, detail=f"Post with id {id} not found")

    if existing_post.user_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Not authorised")

    query.update(post.model_dump(), synchronize_session=False)  # UPDATE posts SET ... WHERE id = %s
    db.commit()
    redis_manager.get_client("posts:all").delete("posts:all")
    return query.first()  # return the updated row


#! DELETE /posts/{id} — deletes a post by id
# status 204 = No Content — success with no response body
@router.delete("/{id}", status_code=204)
def delete_post(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):

    query = db.query(models.Post).filter(models.Post.id == id)

    post = query.first()
    if post is None:
        raise HTTPException(status_code=404, detail=f"Post with id {id} not found")

    if post.user_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Not authorised")

    db.delete(post)
    redis_manager.get_client("posts:all").delete("posts:all")
    db.commit()