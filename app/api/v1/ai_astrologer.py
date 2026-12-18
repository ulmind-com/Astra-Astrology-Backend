"""Astra AI Astrologer API: Chat endpoints, voice transcription, custom rules & feedback."""

import hashlib
import hmac
import uuid
from datetime import datetime
from typing import Annotated

from loguru import logger
from beanie import PydanticObjectId
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, File, Header, Query, Response, UploadFile

from app.api.dependencies import AdminUser, CurrentUser, get_optional_user
from app.core.config import settings
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.pagination import Keyset, PageQuery, keyset_page
from app.models.ai_astrologer import (
    AIChatFeedback,
    AIChatSession,
    AICustomRule,
    AIKnowledgeDoc,
    ChatMessageItem,
)
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.ai_astrologer import (
    AIChatRequest,
    AIChatResponse,
    AICustomRuleCreateRequest,
    AICustomRuleUpdateRequest,
    AIFeedbackApproveRequest,
    AIFeedbackRequest,
)
from app.schemas.common import ApiResponse
from app.services.ai.groq_service import generate_astrology_response, sanitize_kundli_context
from app.services.ai.knowledge_service import (
    approve_feedback_and_learn,
    save_user_feedback,
    seed_initial_knowledge_from_resources,
)

router = APIRouter(tags=["ai-astrologer"])


def _sign_guest_token(session_id: str) -> str:
    secret = (settings.JWT_SECRET_KEY or "change-me").encode("utf-8")
    return hmac.new(secret, f"ai-guest:{session_id}".encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def _assert_session_access(
    session: AIChatSession,
    user: User | None,
    guest_token: str | None = None,
) -> None:
    """Rejects unauthenticated or cross-user access to user-owned or guest AI sessions."""
    is_admin = bool(user and user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN))
    if session.user_id is not None:
        if user is None or (session.user_id != user.id and not is_admin):
            raise ForbiddenError(
                "You do not have permission to access this AI session.",
                error_code="session_access_denied",
            )
        return

    if is_admin:
        return
    expected = _sign_guest_token(session.session_id)
    if not guest_token or not hmac.compare_digest(guest_token, expected):
        raise ForbiddenError(
            "Valid guest session token is required to access this AI session.",
            error_code="session_access_denied",
        )



async def _resolve_birth_details(payload, user, session):
    """Work out which birth details this reading should use.

    Three sources, in order of how specific they are: what the session
    already holds, flat fields sent with this request, and finally the
    user's saved profile. Extracted so the streaming and non-streaming
    endpoints cannot disagree about whose chart is being read.
    """
    # If flat birth parameters were provided, parse them into birth_details
    effective_birth = session.birth_details
    if not effective_birth and payload.birth_date:
        try:
            parts = [p.strip() for p in payload.birth_date.replace("/", "-").split("-") if p.strip()]
            if len(parts) == 3:
                if len(parts[0]) == 4:
                    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                else:
                    day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
            else:
                day, month, year = 1, 1, 2000

            hour = 12
            minute = 0
            if payload.birth_time:
                t_parts = payload.birth_time.strip().split(":")
                if len(t_parts) >= 2:
                    hour = int(t_parts[0])
                    minute = int(t_parts[1])

            effective_birth = {
                "name": (user.full_name if user else "User") or "User",
                "gender": "male",
                "day": day,
                "month": month,
                "year": year,
                "hour": hour,
                "minute": minute,
                "place": payload.birth_place or "Kolkata",
                "lat": float(payload.latitude or 22.5726),
                "lon": float(payload.longitude or 88.3639),
            }
            session.birth_details = effective_birth
        except Exception:
            pass

    # If still no birth details passed, check if logged in user has birth profile saved
    if not effective_birth and user and user.profile:
        p = user.profile
        if p.birth_date:
            try:
                hour = p.birth_time.hour if p.birth_time else 12
                minute = p.birth_time.minute if p.birth_time else 0
                effective_birth = {
                    "name": user.full_name or "Native",
                    "gender": p.gender or "male",
                    "day": p.birth_date.day,
                    "month": p.birth_date.month,
                    "year": p.birth_date.year,
                    "hour": hour,
                    "minute": minute,
                    "place": p.birth_place or "Kolkata",
                    "lat": p.latitude or 22.5726,
                    "lon": p.longitude or 88.3639,
                }
                session.birth_details = effective_birth
            except Exception:
                pass

    return effective_birth


@router.post("/ai-astrologer/chat", response_model=ApiResponse[AIChatResponse])
@router.post("/ai-chat/message", response_model=ApiResponse[AIChatResponse])
async def send_ai_chat_message(
    payload: AIChatRequest,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    guest_token: str | None = Query(None),
) -> ApiResponse[AIChatResponse]:
    """Sends a question to Astra AI Astrologer and receives a 100% verified Vedic response."""
    session_id = payload.session_id or str(uuid.uuid4())
    effective_guest_token = x_guest_token or guest_token

    # Find or create session
    kundli_digest = sanitize_kundli_context(payload.kundli_context)
    session = await AIChatSession.find_one(AIChatSession.session_id == session_id)
    if not session:
        session = AIChatSession(
            session_id=session_id,
            user_id=user.id if user else None,
            title=(payload.message[:35] + "...") if len(payload.message) > 35 else payload.message,
            birth_details=payload.birth_details.model_dump() if payload.birth_details else None,
            kundli_summary=kundli_digest or None,
            messages=[],
        )
        await session.insert()
        issued_guest_token = _sign_guest_token(session.session_id) if user is None else None
    else:
        _assert_session_access(session, user, effective_guest_token)
        issued_guest_token = None
        if payload.birth_details:
            session.birth_details = payload.birth_details.model_dump()
        if kundli_digest:
            session.kundli_summary = kundli_digest
        if user and not session.user_id:
            session.user_id = user.id

    effective_birth = await _resolve_birth_details(payload, user, session)

    # Append user message
    user_msg_item = ChatMessageItem(role="user", content=payload.message)
    session.messages.append(user_msg_item)

    # Prepare message history for reasoning engine (last 8 messages for context)
    history_to_send = [
        {"role": m.role, "content": m.content}
        for m in session.messages[-8:]
    ]

    # Generate AI synthesis via Groq + NASA JPL ephemeris
    target_lang = (payload.preferred_language or "en").strip().lower() or "en"
    result = await generate_astrology_response(
        messages=history_to_send,
        user_id=user.id if user else None,
        user_birth_details=effective_birth,
        preferred_language=target_lang,
        kundli_summary=session.kundli_summary,
    )

    # Convert citations for chat message item storage
    stored_citations = [
        c["source"] if isinstance(c, dict) and "source" in c else str(c)
        for c in result.get("citations", [])
    ]

    # Append assistant response
    assistant_msg_item = ChatMessageItem(
        role="assistant",
        content=result["reply"],
        citations=stored_citations,
        tools_called=result["tools_called"],
        suggested_followups=result["suggested_followups"],
    )
    session.messages.append(assistant_msg_item)
    await session.save()

    return ApiResponse(
        data=AIChatResponse(
            session_id=session.session_id,
            guest_token=issued_guest_token,
            reply=result["reply"],
            language=target_lang,
            tools_called=result["tools_called"],
            citations=result["citations"],
            suggested_followups=result["suggested_followups"],
        )
    )



@router.post(
    "/ai-astrologer/chat/stream",
    summary="Ask the astrologer and receive the reply as it is written",
)
async def stream_ai_chat_message(
    payload: AIChatRequest,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    guest_token: str | None = Query(None),
):
    """The same conversation as `/chat`, delivered as server-sent events.

    Waiting ten seconds at an empty bubble is most of what makes an assistant
    feel like a form rather than a person. The answer is identical; it simply
    arrives as it is written, with a line of status while the chart is being
    read so the pause is explained rather than blank.

    The session is saved once, when the stream finishes. A reader who closes
    the tab halfway leaves no half-written reply in their history.
    """
    import json as _json

    from fastapi.responses import StreamingResponse

    from app.services.ai.groq_service import stream_astrology_response

    session_id = payload.session_id or str(uuid.uuid4())
    effective_guest_token = x_guest_token or guest_token
    kundli_digest = sanitize_kundli_context(payload.kundli_context)
    session = await AIChatSession.find_one(AIChatSession.session_id == session_id)
    if not session:
        session = AIChatSession(
            session_id=session_id,
            user_id=user.id if user else None,
            title=(payload.message[:35] + "...") if len(payload.message) > 35 else payload.message,
            birth_details=payload.birth_details.model_dump() if payload.birth_details else None,
            kundli_summary=kundli_digest or None,
            messages=[],
        )
        await session.insert()
        issued_guest_token = _sign_guest_token(session.session_id) if user is None else None
    else:
        _assert_session_access(session, user, effective_guest_token)
        issued_guest_token = None
        if payload.birth_details:
            session.birth_details = payload.birth_details.model_dump()
        if kundli_digest:
            session.kundli_summary = kundli_digest
        if user and not session.user_id:
            session.user_id = user.id

    effective_birth = await _resolve_birth_details(payload, user, session)

    session.messages.append(ChatMessageItem(role="user", content=payload.message))
    history_to_send = [{"role": m.role, "content": m.content} for m in session.messages[-8:]]

    target_lang = (payload.preferred_language or "en").strip().lower() or "en"

    async def events():
        final: dict | None = None
        try:
            async for event in stream_astrology_response(
                messages=history_to_send,
                user_birth_details=effective_birth,
                preferred_language=target_lang,
                user_id=user.id if user else None,
                kundli_summary=session.kundli_summary,
            ):
                if event.get("type") == "done":
                    final = event
                payload_out = dict(event)
                payload_out["session_id"] = session.session_id
                if issued_guest_token and event.get("type") == "done":
                    payload_out["guest_token"] = issued_guest_token
                yield f"data: {_json.dumps(payload_out, ensure_ascii=False)}\n\n"
        except Exception:  # noqa: BLE001 - the reader must not get a dead stream
            logger.exception("AI stream failed")
            err_msg = (
                "উত্তর প্রদানে সাময়িক সমস্যা হয়েছে। অনুগ্রহ করে আবার চেষ্টা করুন।"
                if target_lang == "bn"
                else "उत्तर देने में समस्या आई। कृपया पुनः प्रयास करें।"
                if target_lang == "hi"
                else "Something went wrong while answering. Please try again."
            )
            yield (
                "data: "
                + _json.dumps(
                    {
                        "type": "error",
                        "message": err_msg,
                    },
                    ensure_ascii=False,
                )
                + "\n\n"
            )

        if final and final.get("reply"):
            try:
                session.messages.append(
                    ChatMessageItem(
                        role="assistant",
                        content=final["reply"],
                        citations=[
                            c["source"] if isinstance(c, dict) and "source" in c else str(c)
                            for c in final.get("citations", [])
                        ],
                        tools_called=final.get("tools_called", []),
                        suggested_followups=final.get("suggested_followups", []),
                    )
                )
                await session.save()
            except Exception:  # noqa: BLE001 - the answer was delivered either way
                logger.exception("Could not save the streamed session")

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            # Nginx buffers proxied responses by default, which would hold the
            # whole stream back and deliver it as one lump — the exact problem
            # this endpoint exists to solve.
            "X-Accel-Buffering": "no",
        },
    )

@router.get("/ai-astrologer/session/{session_id}", response_model=ApiResponse[dict])
@router.get("/ai-chat/session/{session_id}", response_model=ApiResponse[dict])
async def get_ai_chat_session(
    session_id: str,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    guest_token: str | None = Query(None),
) -> ApiResponse[dict]:
    """Retrieves conversation history for a given session."""
    session = await AIChatSession.find_one(AIChatSession.session_id == session_id)
    if not session:
        raise NotFoundError("Session not found", error_code="session_not_found")
    _assert_session_access(session, user, x_guest_token or guest_token)

    return ApiResponse(
        data={
            "session_id": session.session_id,
            "title": session.title,
            "birth_details": session.birth_details,
            "messages": [m.model_dump() for m in session.messages],
            "updated_at": session.updated_at,
        }
    )


class AIChatPdfRequest(BaseModel):
    session_id: str | None = None
    session_data: dict | None = None
    subject_name: str = Field(default="Seeker", max_length=80)
    language: str = Field(default="en")


@router.get("/ai-astrologer/session/{session_id}/pdf", response_class=Response)
@router.get("/ai-chat/session/{session_id}/pdf", response_class=Response)
async def download_ai_chat_session_pdf(
    session_id: str,
    language: str = Query(default="en"),
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    guest_token: str | None = Query(None),
) -> Response:
    import asyncio

    from app.services.report_store.ai_chat_pdf import generate_ai_chat_pdf
    from app.services.report_store.pdf_helpers import norm_lang, pdf_response

    session = await AIChatSession.find_one(AIChatSession.session_id == session_id)
    if not session:
        raise NotFoundError("Session not found", error_code="session_not_found")
    _assert_session_access(session, user, x_guest_token or guest_token)
    payload_data = {
        "session_id": session.session_id,
        "title": session.title,
        "birth_details": session.birth_details,
        "messages": [m.model_dump() for m in session.messages],
    }
    subj = (getattr(user, "full_name", None) if user else None) or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_ai_chat_pdf, payload_data, subject_name=subj, lang=norm_lang(language)
    )
    return pdf_response(pdf_bytes, "AIConsultation", subj)


@router.post("/ai-astrologer/pdf", response_class=Response)
@router.post("/ai-chat/pdf", response_class=Response)
async def generate_ai_chat_pdf_endpoint(
    payload: AIChatPdfRequest,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
) -> Response:
    import asyncio

    from app.services.report_store.ai_chat_pdf import generate_ai_chat_pdf
    from app.services.report_store.pdf_helpers import norm_lang, pdf_response

    data = payload.session_data or {}
    if payload.session_id and not data.get("messages"):
        session = await AIChatSession.find_one(AIChatSession.session_id == payload.session_id)
        if not session:
            raise NotFoundError("Session not found", error_code="session_not_found")
        _assert_session_access(session, user, x_guest_token)
        data = {
            "session_id": session.session_id,
            "title": session.title,
            "birth_details": session.birth_details,
            "messages": [m.model_dump() for m in session.messages],
        }
    if not data.get("messages"):
        raise BadRequestError("No conversation messages to export.", error_code="empty_chat")
    subj = payload.subject_name or (getattr(user, "full_name", None) if user else None) or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_ai_chat_pdf, data, subject_name=subj, lang=norm_lang(payload.language)
    )
    return pdf_response(pdf_bytes, "AIConsultation", subj)


class _AISessionRow(BaseModel):
    """One line of the sessions list, without the transcript."""

    id: PydanticObjectId = Field(alias="_id")
    session_id: str
    title: str = ""
    updated_at: datetime
    message_count: int = 0

    class Settings:
        projection = {
            "_id": 1,
            "session_id": 1,
            "title": 1,
            "updated_at": 1,
            "message_count": {"$size": {"$ifNull": ["$messages", []]}},
        }


@router.get("/ai-astrologer/sessions", response_model=ApiResponse[list[dict]])
@router.get("/ai-chat/sessions", response_model=ApiResponse[list[dict]])
async def list_user_ai_sessions(
    response: Response,
    page: PageQuery,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
) -> ApiResponse[list[dict]]:
    """Past AI sessions, most recently used first (latest 20 unpaged).

    Messages are counted in the database: the list never loads a transcript.
    """
    if not user:
        return ApiResponse(data=[])

    result = await keyset_page(
        AIChatSession,
        [AIChatSession.user_id == user.id],
        Keyset(field="updated_at", direction=-1, scope="ai:sessions"),
        page,
        legacy_cap=20,
        projection=_AISessionRow,
    )
    result.apply_headers(response)

    return ApiResponse(
        data=[
            {
                "session_id": s.session_id,
                "title": s.title,
                "message_count": s.message_count,
                "updated_at": s.updated_at,
            }
            for s in result.items
        ]
    )


@router.delete("/ai-astrologer/session/{session_id}", response_model=ApiResponse[dict])
@router.delete("/ai-chat/session/{session_id}", response_model=ApiResponse[dict])
async def delete_ai_chat_session(
    session_id: str,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    guest_token: str | None = Query(None),
) -> ApiResponse[dict]:
    """Deletes an AI chat session."""
    session = await AIChatSession.find_one(AIChatSession.session_id == session_id)
    if session:
        _assert_session_access(session, user, x_guest_token or guest_token)
        await session.delete()
    return ApiResponse(data={"deleted": True})


@router.post("/ai-astrologer/feedback", response_model=ApiResponse[dict])
@router.post("/ai-chat/feedback", response_model=ApiResponse[dict])
async def submit_ai_feedback(
    payload: AIFeedbackRequest,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    guest_token: str | None = Query(None),
) -> ApiResponse[dict]:
    """Submits thumbs up or thumbs down feedback for continuous self-learning."""
    session = await AIChatSession.find_one(AIChatSession.session_id == payload.session_id)
    if not session:
        raise NotFoundError("Session not found", error_code="session_not_found")
    _assert_session_access(session, user, x_guest_token or guest_token)
    user_query = payload.user_query or ""
    ai_response = payload.ai_response or ""

    if session and len(session.messages) > payload.message_index:
        msg = session.messages[payload.message_index]
        if not ai_response:
            ai_response = msg.content
        if payload.message_index > 0 and not user_query:
            user_query = session.messages[payload.message_index - 1].content

    feedback = await save_user_feedback(
        session_id=payload.session_id,
        message_index=payload.message_index,
        user_query=user_query,
        ai_response=ai_response,
        rating=payload.rating,
        feedback_reason=payload.feedback_reason,
    )

    return ApiResponse(data={"feedback_id": str(feedback.id), "status": "recorded"})


@router.post(
    "/ai-chat/voice-transcribe",
    response_model=ApiResponse[dict],
    summary="Turn user speech into text (Groq Whisper Large v3 Turbo)",
)
@router.post(
    "/ai-astrologer/transcribe",
    response_model=ApiResponse[dict],
    summary="Turn a spoken question into text",
)
async def transcribe_voice_message(
    file: Annotated[UploadFile, File(description="A short audio clip")],
    user: CurrentUser,
) -> ApiResponse[dict]:
    """Transcribes user speech (Bengali / English / Hindi) to text using Groq Whisper Large v3 Turbo."""
    from app.services.ai import speech

    contents = await file.read()
    if len(contents) > speech.MAX_BYTES:
        raise BadRequestError(
            "That recording is too long. Please keep it under two minutes.",
            error_code="audio_too_large",
        )
    if len(contents) < 50:
        raise BadRequestError(
            "The recording was empty or too short. Please speak again.",
            error_code="audio_too_short",
        )

    try:
        text = await speech.transcribe(contents, file.filename or "audio.webm")
    except speech.SpeechError as exc:
        raise BadRequestError(str(exc), error_code="transcription_failed") from exc

    return ApiResponse(message="Transcribed.", data={"text": text})


# -----------------------------------------------------------------------------
# Admin Management Endpoints
# -----------------------------------------------------------------------------


@router.get("/admin/ai/knowledge", response_model=ApiResponse[dict])
async def list_admin_knowledge(
    admin: AdminUser,
    category: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    skip: int = Query(0, ge=0),
) -> ApiResponse[dict]:
    """Lists knowledge documents indexed in the database."""
    query = {}
    if category:
        query["category"] = category

    total = await AIKnowledgeDoc.find(query).count()
    docs = (
        await AIKnowledgeDoc.find(query)
        .sort(-AIKnowledgeDoc.created_at)
        .skip(skip)
        .limit(limit)
        .to_list()
    )

    return ApiResponse(
        data={
            "total": total,
            "docs": [
                {
                    "id": str(d.id),
                    "title": d.title,
                    "category": d.category,
                    "source_file": d.source_file,
                    "snippet": d.content[:180] + "...",
                    "created_at": d.created_at,
                }
                for d in docs
            ],
        }
    )


@router.post("/admin/ai/knowledge/seed", response_model=ApiResponse[dict])
async def trigger_knowledge_seed(admin: AdminUser) -> ApiResponse[dict]:
    """Seeds classical scriptures and client resource documents into MongoDB."""
    count = await seed_initial_knowledge_from_resources()
    return ApiResponse(data={"seeded_count": count})


@router.get("/admin/ai/rules", response_model=ApiResponse[list[dict]])
async def list_custom_rules(
    admin: AdminUser,
    limit: int = Query(50, ge=1, le=100),
    skip: int = Query(0, ge=0),
) -> ApiResponse[list[dict]]:
    """Lists custom Q&A rules (paginated)."""
    rules = (
        await AICustomRule.find()
        .sort(-AICustomRule.priority)
        .skip(skip)
        .limit(limit)
        .to_list()
    )
    return ApiResponse(
        data=[
            {
                "id": str(r.id),
                "rule_title": r.rule_title,
                "trigger_keywords": r.trigger_keywords,
                "category": r.category,
                "response_bn": r.response_bn,
                "remedy_bn": r.remedy_bn,
                "priority": r.priority,
                "is_active": r.is_active,
                "created_at": r.created_at,
            }
            for r in rules
        ]
    )


@router.post("/admin/ai/rules", response_model=ApiResponse[dict])
async def create_custom_rule(
    payload: AICustomRuleCreateRequest,
    admin: AdminUser,
) -> ApiResponse[dict]:
    """Creates a new custom rule or verified astrological remedy."""
    rule = AICustomRule(
        rule_title=payload.rule_title,
        trigger_keywords=payload.trigger_keywords,
        category=payload.category,
        response_bn=payload.response_bn,
        response_en=payload.response_en,
        remedy_bn=payload.remedy_bn,
        priority=payload.priority,
        is_active=True,
    )
    await rule.insert()
    return ApiResponse(data={"rule_id": str(rule.id), "status": "created"})


@router.patch("/admin/ai/rules/{rule_id}", response_model=ApiResponse[dict])
@router.put("/admin/ai/rules/{rule_id}", response_model=ApiResponse[dict])
async def update_custom_rule(
    rule_id: str,
    payload: AICustomRuleUpdateRequest,
    admin: AdminUser,
) -> ApiResponse[dict]:
    """Updates an existing custom rule."""
    rule = await AICustomRule.get(PydanticObjectId(rule_id))
    if not rule:
        raise NotFoundError("Rule not found", error_code="rule_not_found")

    if payload.rule_title is not None:
        rule.rule_title = payload.rule_title
    if payload.trigger_keywords is not None:
        rule.trigger_keywords = payload.trigger_keywords
    if payload.category is not None:
        rule.category = payload.category
    if payload.response_bn is not None:
        rule.response_bn = payload.response_bn
    if payload.remedy_bn is not None:
        rule.remedy_bn = payload.remedy_bn
    if payload.priority is not None:
        rule.priority = payload.priority
    if payload.is_active is not None:
        rule.is_active = payload.is_active

    await rule.save()
    return ApiResponse(data={"rule_id": str(rule.id), "status": "updated"})


@router.delete("/admin/ai/rules/{rule_id}", response_model=ApiResponse[dict])
async def delete_custom_rule(rule_id: str, admin: AdminUser) -> ApiResponse[dict]:
    """Deletes a custom rule."""
    rule = await AICustomRule.get(PydanticObjectId(rule_id))
    if rule:
        await rule.delete()
    return ApiResponse(data={"deleted": True})


@router.get("/admin/ai/feedback", response_model=ApiResponse[list[dict]])
async def list_flagged_feedback(
    admin: AdminUser,
    limit: int = Query(50, ge=1, le=100),
) -> ApiResponse[list[dict]]:
    """Lists user feedback (especially thumbs-down) for human-in-the-loop review and learning."""
    feedbacks = (
        await AIChatFeedback.find(AIChatFeedback.rating == -1)
        .sort(-AIChatFeedback.created_at)
        .limit(limit)
        .to_list()
    )

    return ApiResponse(
        data=[
            {
                "id": str(f.id),
                "session_id": f.session_id,
                "user_query": f.user_query,
                "ai_response": f.ai_response,
                "rating": f.rating,
                "feedback_reason": f.feedback_reason,
                "reviewed_by_admin": f.reviewed_by_admin,
                "admin_corrected_response": f.admin_corrected_response,
                "added_to_knowledge": f.added_to_knowledge,
                "created_at": f.created_at,
            }
            for f in feedbacks
        ]
    )


@router.post("/admin/ai/feedback/{feedback_id}/approve", response_model=ApiResponse[dict])
async def approve_and_learn_feedback(
    feedback_id: str,
    payload: AIFeedbackApproveRequest,
    admin: AdminUser,
) -> ApiResponse[dict]:
    """Admin corrects an AI response and permanently adds it as a learned custom rule."""
    rule = await approve_feedback_and_learn(
        feedback_id=feedback_id,
        admin_corrected_response=payload.admin_corrected_response,
        rule_title=payload.rule_title,
        keywords=payload.keywords,
    )
    return ApiResponse(data={"rule_id": str(rule.id), "status": "learned"})


@router.delete(
    "/ai-astrologer/memory",
    response_model=ApiResponse[dict],
    summary="Purge cosmic memory and past conversation history",
)
@router.delete(
    "/ai-chat/memory",
    response_model=ApiResponse[dict],
    summary="Purge cosmic memory and past conversation history (alias)",
)
async def forget_memory(
    session_id: str | None = Query(None, description="Optional session ID to purge"),
    guest_token: str | None = Query(None, description="Guest session token for anonymous sessions"),
    x_guest_token: Annotated[str | None, Header(alias="X-Guest-Token")] = None,
    user: Annotated[User | None, Depends(get_optional_user)] = None,
) -> ApiResponse[dict]:
    """Permanently erase remembered cosmic facts and chat sessions.

    Guarantees privacy: wipes both AIUserMemory (learned personal astrological context)
    and AIChatSession records from the database.
    """
    from app.services.ai import memory as ai_memory

    cleared = False
    deleted_sessions = 0
    clean_session_id = session_id.strip() if session_id and session_id.strip() else None
    effective_guest_token = x_guest_token or guest_token

    if user:
        cleared = await ai_memory.forget(user.id)
        # Purge all sessions belonging to the user
        user_sessions = await AIChatSession.find(AIChatSession.user_id == user.id).to_list()
        for s in user_sessions:
            await s.delete()
            deleted_sessions += 1
    elif clean_session_id:
        cleared = True
    else:
        raise UnauthorizedError("Sign in or provide a session ID to purge AI memory.")

    if clean_session_id:
        curr_session = await AIChatSession.find_one(AIChatSession.session_id == clean_session_id)
        if curr_session:
            _assert_session_access(curr_session, user, effective_guest_token)
            await curr_session.delete()
            deleted_sessions += 1

    return ApiResponse(
        message="AI memory and past conversations permanently purged." if (cleared or deleted_sessions > 0) else "There was nothing remembered.",
        data={"cleared": True, "deleted_sessions": deleted_sessions},
    )
