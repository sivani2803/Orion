"""Repository for Conversation and ConversationMessage persistence."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.conversation import Conversation, ConversationMessage
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    """Data access layer for user-isolated AI conversation threads."""

    def __init__(self) -> None:
        super().__init__(Conversation)

    def create_conversation(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int | None,
        version_id: int | None,
        title: str,
    ) -> Conversation:
        conv = Conversation(
            user_id=user_id,
            dataset_id=dataset_id,
            version_id=version_id,
            title=title[:250] or "ORION Analysis Conversation",
        )
        return self.save(db, conv)

    def get_owned_conversation(
        self, db: Session, conversation_id: int, user_id: int
    ) -> Conversation:
        stmt = (
            select(Conversation)
            .options(joinedload(Conversation.messages))
            .where(Conversation.id == conversation_id)
        )
        conv = db.execute(stmt).unique().scalar_one_or_none()
        if conv is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conversation {conversation_id} not found.",
            )
        if conv.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this conversation.",
            )
        return conv

    def list_for_user(
        self, db: Session, user_id: int, *, limit: int = 50
    ) -> list[tuple[Conversation, int]]:
        stmt = (
            select(Conversation, func.count(ConversationMessage.id))
            .outerjoin(
                ConversationMessage,
                ConversationMessage.conversation_id == Conversation.id,
            )
            .where(Conversation.user_id == user_id)
            .group_by(Conversation.id)
            .order_by(desc(Conversation.updated_at), desc(Conversation.id))
            .limit(limit)
        )
        return [(row[0], int(row[1])) for row in db.execute(stmt).all()]

    def add_message(
        self,
        db: Session,
        *,
        conversation: Conversation,
        role: str,
        content: str,
        intent: str | None = None,
        execution_plan_json: dict[str, Any] | None = None,
        computed_result_json: dict[str, Any] | None = None,
        visualization_json: dict[str, Any] | None = None,
        used_fallback: bool = False,
        model_name: str | None = None,
    ) -> ConversationMessage:
        msg = ConversationMessage(
            conversation_id=conversation.id,
            role=role,
            content=content,
            intent=intent,
            execution_plan_json=execution_plan_json,
            computed_result_json=computed_result_json,
            visualization_json=visualization_json,
            used_fallback=used_fallback,
            model_name=model_name,
        )
        db.add(msg)
        db.add(conversation)
        db.commit()
        db.refresh(msg)
        return msg
