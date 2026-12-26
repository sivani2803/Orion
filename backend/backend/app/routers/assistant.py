"""ORION AI conversational assistant endpoints (/api/v1/assistant)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.narrative_generator import NarrativeGenerator
from app.ai.query_executor import QueryExecutor
from app.ai.query_planner import QueryPlanner
from app.ai.query_validator import QueryValidator
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    ConversationDetailResponse,
    ConversationMessageSchema,
    ConversationSummaryResponse,
)
from app.schemas.common import MessageResponse
from app.services.dataset_service import DatasetService
from app.utils.logger import get_logger
from app.utils.security import detect_prompt_injection, sanitize_user_prompt

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])
logger = get_logger("assistant")

_dataset_service = DatasetService()
_conv_repo = ConversationRepository()
_planner = QueryPlanner()
_validator = QueryValidator()
_executor = QueryExecutor()
_narrator = NarrativeGenerator()


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    summary="Ask a natural-language analytical question about a dataset",
)
def chat_with_dataset(
    payload: AssistantChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssistantChatResponse:
    """Execute the 11-step validated analytical assistant workflow (Groq + safe fallback)."""
    settings = get_settings()
    question = sanitize_user_prompt(payload.question)
    if len(question) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question is empty or invalid.",
        )

    injection_hits = detect_prompt_injection(question)
    if injection_hits:
        logger.warning(
            "Prompt injection pattern blocked for user %s: %s",
            current_user.id,
            injection_hits,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your message contained restricted instruction-override or code-execution syntax. Please rephrase as a data analysis question.",
        )

    # Load dataset & schema (strictly ownership-checked)
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, payload.dataset_id, version_id=payload.version_id
    )

    # Create or load owned conversation thread
    if payload.conversation_id is not None:
        conversation = _conv_repo.get_owned_conversation(db, payload.conversation_id, current_user.id)
    else:
        conversation = _conv_repo.create_conversation(
            db,
            user_id=current_user.id,
            dataset_id=dataset.id,
            version_id=version.id,
            title=question[:80],
        )

    history_context = [
        {
            "role": m.role,
            "content": m.content[:300],
            "intent": m.intent,
            "execution_plan": m.execution_plan_json,
        }
        for m in conversation.messages[-6:]
    ]

    columns_meta = [
        {
            "column_name": c.column_name,
            "semantic_type": c.semantic_type,
            "is_identifier": c.is_identifier,
            "unique_count": c.unique_count,
            "stats_json": c.stats_json,
        }
        for c in version.columns
    ]

    # Allow sample rows ONLY if server allows AND user explicitly authorized via preference or request
    allow_samples = bool(
        settings.GROQ_ALLOW_SAMPLE_ROWS
        and (
            payload.allow_sample_rows
            or (current_user.preferences and current_user.preferences.allow_ai_sample_rows)
        )
    )

    # Save user prompt turn
    _conv_repo.add_message(
        db,
        conversation=conversation,
        role="user",
        content=question,
    )

    # Plan -> Validate -> Execute -> Narrate
    raw_plan, plan_fallback, plan_model = _planner.build_plan(
        question=question,
        df=df,
        columns_meta=columns_meta,
        history_context=history_context,
        allow_sample_rows=allow_samples,
    )
    validated_plan = _validator.validate(raw_plan, df)
    computed_result, recommended_viz = _executor.execute(validated_plan, df)
    narrative, narr_fallback, narr_model = _narrator.generate_answer(
        question=question,
        plan=validated_plan,
        computed_result=computed_result,
    )

    used_fallback = plan_fallback or narr_fallback
    model_used = narr_model if not narr_fallback else plan_model

    assistant_msg = _conv_repo.add_message(
        db,
        conversation=conversation,
        role="assistant",
        content=narrative,
        intent=validated_plan.intent,
        execution_plan_json=validated_plan.model_dump(),
        computed_result_json=computed_result,
        visualization_json=recommended_viz,
        used_fallback=used_fallback,
        model_name=model_used,
    )

    return AssistantChatResponse(
        conversation_id=conversation.id,
        dataset_id=dataset.id,
        version_id=version.id,
        message_id=assistant_msg.id,
        question=question,
        intent=validated_plan.intent,
        execution_plan=validated_plan.model_dump(),
        computed_result=computed_result,
        recommended_visualization=recommended_viz,
        narrative=narrative,
        used_fallback=used_fallback,
        model_name=model_used,
        created_at=assistant_msg.created_at,
    )


@router.get(
    "/conversations",
    response_model=list[ConversationSummaryResponse],
    summary="List AI assistant conversations for the current user",
)
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationSummaryResponse]:
    rows = _conv_repo.list_for_user(db, current_user.id)
    return [
        ConversationSummaryResponse(
            id=conv.id,
            dataset_id=conv.dataset_id,
            version_id=conv.version_id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=msg_count,
        )
        for conv, msg_count in rows
    ]


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Retrieve a conversation thread and all its messages",
)
def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    conv = _conv_repo.get_owned_conversation(db, conversation_id, current_user.id)
    return ConversationDetailResponse(
        id=conv.id,
        dataset_id=conv.dataset_id,
        version_id=conv.version_id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[ConversationMessageSchema.model_validate(m) for m in conv.messages],
    )


@router.delete(
    "/conversations/{conversation_id}",
    response_model=MessageResponse,
    summary="Delete a user-owned conversation thread",
)
def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    conv = _conv_repo.get_owned_conversation(db, conversation_id, current_user.id)
    _conv_repo.delete(db, conv)
    return MessageResponse(message=f"Conversation {conversation_id} deleted successfully.")
