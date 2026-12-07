from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core import oauth2
from app.db import models
from app.schemas import FollowResponse, FollowStats, UnfollowResponse

router = APIRouter(
    prefix="/follow",
    tags=['Follows']
)


# ! GET LIST OF USER IDS FOLLOWED BY CURRENT USER
@router.get("/me", response_model=List[int])
def get_my_following(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
):
    rows = (
        db.query(models.Follows.user_id)
        .filter(models.Follows.follower_id == current_user.id)
        .all()
    )
    return [row[0] for row in rows]


# ! GET OWN FOLLOW INFO
@router.get("/me/followstats", response_model=FollowStats)
def get_my_follow_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(oauth2.get_current_user),
):
    row = (
        db.query(models.User.followers, models.User.following)
        .filter(models.User.id == current_user.id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {current_user.id} not found",
        )

    return {"followers": row.followers, "following": row.following}


# ! GET FOLLOW INFO
@router.get("/{id}/followstats", response_model=FollowStats)
def get_user_follow_stats(id: int, db: Session = Depends(get_db)):
    row = (
        db.query(models.User.followers, models.User.following)
        .filter(models.User.id == id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {id} not found",
        )

    return {"followers": row.followers, "following": row.following}


# ! Follow
@router.post("/{id}", status_code=status.HTTP_201_CREATED, response_model=FollowResponse)
def follow(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    if id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot follow yourself",
        )

    # 1. Check if the user exists before following
    user = db.query(models.User).filter(models.User.id == id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with id {id} does not exist")

    # 2. Check if already followed
    existing_follow = db.query(models.Follows).filter(
        models.Follows.user_id == id,
        models.Follows.follower_id == current_user.id
    ).first()

    if existing_follow:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already Followed")

    # 3. Create the follow
    new_follow = models.Follows(
        user_id=id,
        follower_id=current_user.id
    )
    db.add(new_follow)

    # 4. Increment follower and following counts
    db.query(models.User).filter(models.User.id == id).update(
        {models.User.followers: models.User.followers + 1},
        synchronize_session=False
    )
    db.query(models.User).filter(models.User.id == current_user.id).update(
        {models.User.following: models.User.following + 1},
        synchronize_session=False
    )

    db.commit()
    db.refresh(new_follow)
    return new_follow


# ! UNFOLLOW
@router.delete("/{id}", status_code=status.HTTP_200_OK, response_model=UnfollowResponse)
def unfollow(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    if id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot unfollow yourself",
        )

    # 1. Check if the user exists before unfollowing
    user = db.query(models.User).filter(models.User.id == id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with id {id} does not exist")

    # 2. Check if follow exists
    existing_follow = db.query(models.Follows).filter(
        models.Follows.user_id == id,
        models.Follows.follower_id == current_user.id
    ).first()

    if existing_follow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Follow with id {id} not found")

    db.delete(existing_follow)

    # 3. Decrement follower and following counts safely (never below 0)
    db.query(models.User).filter(models.User.id == id).update(
        {models.User.followers: func.greatest(models.User.followers - 1, 0)},
        synchronize_session=False
    )
    db.query(models.User).filter(models.User.id == current_user.id).update(
        {models.User.following: func.greatest(models.User.following - 1, 0)},
        synchronize_session=False
    )

    db.commit()
    return {"message": "successfully unfollowed"}
