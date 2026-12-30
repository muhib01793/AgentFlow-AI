"""AI Chat Assistant routes with conversation persistence, RAG, memory, tools, and streaming."""

import json
import re
from typing import AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import normalize_gemini_model, settings
from app.core.security import get_current_user, rate_limit
from app.database.session import get_db
from app.memory.manager import retrieve_relevant_memories
from app.models.chat import Conversation, Message
from app.models.user import User, UserSettings
from app.rag.pipeline import query_user_documents
from app.schemas.chat import (
    ChatRequest,
    ConversationDetailResponse,
    ConversationResponse,
    ConversationUpdate,
    MessageResponse,
)
from app.services.llm_provider import LLMNotConfiguredError, LLMProviderFactory
from app.tools.base import execute_with_timeout
from app.tools.calculator import safe_calculate
from app.tools.web_search import run_tavily_search

router = APIRouter(prefix="/api", tags=["Chat"])

MATH_PATTERN = re.compile(r"(?:calculate|compute|what is)\s+([0-9+\-*/().\s^]+)", re.IGNORECASE)


async def _prepare_context_and_tools(
    db: AsyncSession,
    user: User,
    payload: ChatRequest,
) -> tuple[str, list[dict], list[dict]]:
    sources: list[dict] = []
    tool_calls: list[dict] = []
    context_parts: list[str] = []

    # 1. Long-term & semantic memory
    memories = await retrieve_relevant_memories(db, user.id, payload.message, top_k=4)
    if memories:
        mem_lines = [f"- {m['content']}" for m in memories]
        context_parts.append("User Memories:\n" + "\n".join(mem_lines))

    # 2. User-isolated RAG document retrieval
    if payload.use_rag:
        doc_chunks = query_user_documents(user.id, payload.message, top_k=4)
        if doc_chunks:
            doc_lines = []
            for chunk in doc_chunks:
                meta = chunk.get("metadata", {})
                fname = meta.get("filename", "document")
                c_idx = meta.get("chunk_index", 0)
                doc_lines.append(f"[{fname} #chunk {c_idx}]: {chunk['content']}")
                sources.append({"title": f"{fname} (chunk {c_idx})", "url": f"document://{meta.get('document_id', '')}"})
            context_parts.append("Relevant Document Excerpts:\n" + "\n".join(doc_lines))
            tool_calls.append({"tool": "rag_retrieval", "status": "success", "hits": len(doc_chunks)})

    # 3. Optional calculator tool invocation
    math_match = MATH_PATTERN.search(payload.message)
    if math_match:
        expr = math_match.group(1).strip()
        calc_res = await execute_with_timeout("calculator", safe_calculate, expr)
        tool_calls.append(
            {
                "tool": "calculator",
                "status": "success" if calc_res.success else "error",
                "result": calc_res.output if calc_res.success else calc_res.error,
            }
        )
        if calc_res.success:
            context_parts.append(f"Calculator Tool Result for '{expr}': {calc_res.output['result']}")

    # 4. Optional Tavily web search
    if payload.use_web_search:
        search_res = await execute_with_timeout("web_search", run_tavily_search, payload.message, max_results=4)
        tool_calls.append(
            {
                "tool": "web_search",
                "status": "success" if search_res.success else "error",
                "error": search_res.error,
            }
        )
        if search_res.success and isinstance(search_res.output, dict):
            results = search_res.output.get("results", [])
            sources.extend(search_res.output.get("sources", []))
            if results:
                web_lines = [f"- {r['title']} ({r['url']}): {r['snippet']}" for r in results]
                context_parts.append("Live Web Search Results:\n" + "\n".join(web_lines))

    return "\n\n".join(context_parts), sources, tool_calls


@router.post("/chat", dependencies=[Depends(rate_limit(max_requests=40, window_seconds=60))])
async def chat_endpoint(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Load or create conversation
    if payload.conversation_id:
        res = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == payload.conversation_id, Conversation.user_id == current_user.id)
        )
        conv = res.scalar_one_or_none()
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    else:
        title = payload.message.strip()[:60] or "New Conversation"
        conv = Conversation(
            user_id=current_user.id,
            title=title,
            model=normalize_gemini_model(payload.model, settings.GEMINI_MODEL),
        )
        db.add(conv)
        await db.flush()

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
    )
    db.add(user_msg)
    await db.commit()

    # Load recent history
    hist_res = await db.execute(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at.asc())
    )
    history = list(hist_res.scalars().all())[-12:]

    # User settings
    settings_res = await db.execute(select(UserSettings).where(UserSettings.user_id == current_user.id))
    user_settings = settings_res.scalar_one_or_none()
    provider_name = user_settings.preferred_llm_provider if user_settings else settings.DEFAULT_LLM_PROVIDER
    raw_model = payload.model or (user_settings.preferred_model if user_settings else settings.GEMINI_MODEL)
    model_name = normalize_gemini_model(raw_model, settings.GEMINI_MODEL)

    context_block, sources, tool_calls = await _prepare_context_and_tools(db, current_user, payload)

    system_prompt = (
        "You are AgentFlow AI, an enterprise autonomous research and productivity assistant. "
        "Ground your answers in the provided context, document excerpts, and web search results when available. "
        "Cite sources cleanly and never fabricate URLs."
    )
    if context_block:
        system_prompt += f"\n\n{context_block}"

    lc_messages = [SystemMessage(content=system_prompt)]
    for m in history:
        if m.role == "user":
            lc_messages.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            lc_messages.append(AIMessage(content=m.content))

    provider = LLMProviderFactory.get_provider(provider_name)

    if payload.stream:
        async def event_stream() -> AsyncGenerator[str, None]:
            full_text = ""
            yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv.id, 'sources': sources, 'tool_calls': tool_calls})}\n\n"
            try:
                llm = provider.get_chat_model(model_name=model_name, streaming=True)
                async for chunk in llm.astream(lc_messages):
                    token = str(chunk.content or "")
                    if token:
                        full_text += token
                        yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
            except LLMNotConfiguredError as exc:
                full_text = f"LLM not configured: {exc}"
                yield f"data: {json.dumps({'type': 'error', 'content': full_text})}\n\n"
            except Exception as exc:
                full_text = f"Error generating response: {exc}"
                yield f"data: {json.dumps({'type': 'error', 'content': full_text})}\n\n"

            assistant_msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content=full_text,
                sources=sources or None,
                tool_calls=tool_calls or None,
                agent_status="completed",
            )
            db.add(assistant_msg)
            await db.commit()
            await db.refresh(assistant_msg)
            yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg.id})}\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    # Non-streaming response
    try:
        llm = provider.get_chat_model(model_name=model_name, streaming=False)
        resp = await llm.ainvoke(lc_messages)
        reply_text = str(resp.content)
        agent_status = "completed"
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"LLM error: {exc}") from exc

    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        sources=sources or None,
        tool_calls=tool_calls or None,
        agent_status=agent_status,
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)

    return {
        "conversation_id": conv.id,
        "message": MessageResponse.model_validate(assistant_msg),
    }


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    return [ConversationResponse.model_validate(c) for c in res.scalars().all()]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return ConversationDetailResponse.model_validate(conv)


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
async def rename_conversation(
    conversation_id: str,
    payload: ConversationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    conv.title = payload.title.strip()
    await db.commit()
    await db.refresh(conv)
    return ConversationResponse.model_validate(conv)


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    await db.delete(conv)
    await db.commit()
    return {"message": "Conversation deleted"}
