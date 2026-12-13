from sqlalchemy import Index, Column, Integer, String, Boolean, TIMESTAMP, text, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.db.database import Base


class Post(Base):
    __tablename__ = "posts"

    id         = Column(Integer, primary_key=True, nullable=False)
    title      = Column(String, nullable=False)
    content    = Column(String, nullable=False)
    published  = Column(Boolean, server_default='TRUE', nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    like_count = Column(Integer, nullable=False, server_default="0")

    __table_args__ = (
        Index("idx_posts_user_created", "user_id", "created_at"),
    )
    user = relationship("User")


class User(Base):
    __tablename__ = "users"

    id       = Column(Integer, primary_key=True, nullable=False)
    email    = Column(String, nullable=False, unique=True)
    password = Column(String, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))
    role     = Column(String, nullable=False, server_default="USER")  # USER / ADMIN
    bio = Column(String, nullable=False, server_default="I am an Autocrat User")
    followers = Column(Integer, nullable=False, server_default="0")
    following = Column(Integer, nullable=False, server_default="0")
    profile_picture_url = Column(String, nullable=True)

class Votes(Base):
    __tablename__ = "votes"

    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    __table_args__ = (
        Index("idx_votes_user_id", "user_id"),
    )

class Comments(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"))
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    content = Column(String, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))

    __table_args__ = (
        Index("idx_comments_post_created", "post_id", "created_at"),
    )
    user = relationship("User")

class Follows(Base):
    __tablename__ = "follows"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    follower_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=text('now()'))
    #     SELECT u.*
        # FROM follows f
        # JOIN users u
        # ON f.user_id = u.id;
    user = relationship("User", foreign_keys=[user_id])
    follower = relationship("User", foreign_keys=[follower_id])

    __table_args__ = (
        CheckConstraint(
            "user_id != follower_id",
            name="ck_follows_no_self_follow"
        ),
        Index("idx_follows_follower_id", "follower_id"),
    )

    
