"""Repository for User and UserPreference database access."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.user import User, UserPreference
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Data access layer for users and user preferences."""

    def __init__(self) -> None:
        super().__init__(User)

    def get_by_id(self, db: Session, user_id: int) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.preferences))
            .where(User.id == user_id)
        )
        return db.execute(stmt).scalar_one_or_none()

    def get_by_email(self, db: Session, email: str) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.preferences))
            .where(func.lower(User.email) == email.strip().lower())
        )
        return db.execute(stmt).scalar_one_or_none()

    def get_by_username(self, db: Session, username: str) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.preferences))
            .where(func.lower(User.username) == username.strip().lower())
        )
        return db.execute(stmt).scalar_one_or_none()

    def get_by_identifier(self, db: Session, identifier: str) -> User | None:
        cleaned = identifier.strip().lower()
        stmt = (
            select(User)
            .options(joinedload(User.preferences))
            .where(
                (func.lower(User.email) == cleaned)
                | (func.lower(User.username) == cleaned)
            )
        )
        return db.execute(stmt).scalar_one_or_none()

    def create_user(
        self,
        db: Session,
        *,
        email: str,
        username: str,
        full_name: str,
        password_hash: str,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            username=username.strip(),
            full_name=full_name.strip(),
            password_hash=password_hash,
            role="user",
            is_active=True,
        )
        prefs = UserPreference(user=user)
        db.add(user)
        db.add(prefs)
        db.commit()
        db.refresh(user)
        return self.get_by_id(db, user.id) or user

    def get_or_create_preferences(self, db: Session, user_id: int) -> UserPreference:
        stmt = select(UserPreference).where(UserPreference.user_id == user_id)
        prefs = db.execute(stmt).scalar_one_or_none()
        if prefs is None:
            prefs = UserPreference(user_id=user_id)
            db.add(prefs)
            db.commit()
            db.refresh(prefs)
        return prefs
