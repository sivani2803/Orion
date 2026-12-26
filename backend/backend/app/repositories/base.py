"""Base repository utilities for database persistence."""

from __future__ import annotations

from typing import Generic, Type, TypeVar

from sqlalchemy.orm import Session

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Generic CRUD helpers shared across domain repositories."""

    def __init__(self, model: Type[ModelT]) -> None:
        self.model = model

    def get(self, db: Session, obj_id: int) -> ModelT | None:
        return db.get(self.model, obj_id)

    def save(self, db: Session, instance: ModelT) -> ModelT:
        db.add(instance)
        db.commit()
        db.refresh(instance)
        return instance

    def delete(self, db: Session, instance: ModelT) -> None:
        db.delete(instance)
        db.commit()
