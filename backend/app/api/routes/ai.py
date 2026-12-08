from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import require_workspace_role
from app.db.engine import get_db
from app.db.models import AISummary, GrowthRecommendation
from app.repositories.ai_repo import AIRepository
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.api import (
    AISummaryGenerateRequest,
    AISummaryResponse,
    ChatMessageResponse,
    ChatRequest,
    ChatSessionResponse,
    RecommendationResponse,
    RecommendationUpdateRequest,
)
from app.services.ai_service import (
    answer_growth_analyst,
    generate_executive_summary,
    generate_recommendations_batch,
)
from app.services.analytics_service import build_analytics_context

router = APIRouter(prefix="/workspaces/{workspace_id}/ai", tags=["AI Growth Copilot"])


def _summary_to_schema(s: AISummary) -> AISummaryResponse:
    return AISummaryResponse(
        id=s.id,
        focus_area=s.focus_area,
        headline=s.headline,
        executive_summary=s.executive_summary,
        key_wins=s.key_wins_json,
        risk_alerts=s.risk_alerts_json,
        model_used=s.model_used,
        generated_at=s.generated_at,
    )


def _rec_to_schema(r: GrowthRecommendation) -> RecommendationResponse:
    return RecommendationResponse(
        id=r.id,
        title=r.title,
        category=r.category,
        rationale=r.rationale,
        action_steps=r.action_steps_json,
        impact_score=r.impact_score,
        confidence_score=r.confidence_score,
        effort_score=r.effort_score,
        priority_score=r.priority_score,
        expected_arr_lift=r.expected_arr_lift,
        status=r.status,
        created_at=r.created_at,
    )


def _load_context(db: Session, workspace) -> dict:
    a_repo = AnalyticsRepository(db)
    return build_analytics_context(
        workspace=workspace,
        snapshots=a_repo.get_snapshots(workspace.id, limit=12),
        channels=a_repo.list_channels(workspace.id),
        funnel=a_repo.list_funnel_stages(workspace.id),
        cohorts=a_repo.list_cohorts(workspace.id),
    )


@router.get("/summary", response_model=AISummaryResponse)
async def get_ai_summary(
    focus_area: Optional[str] = Query(default=None),
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    ai_repo = AIRepository(db)
    summary = ai_repo.get_latest_summary(workspace.id, focus_area=focus_area)
    if summary is None:
        context = _load_context(db, workspace)
        res = await generate_executive_summary(context, focus_area=focus_area or "overall")
        summary = ai_repo.save_summary(
            AISummary(
                workspace_id=workspace.id,
                focus_area=focus_area or "overall",
                headline=res["headline"],
                executive_summary=res["executive_summary"],
                key_wins_json=res["key_wins"],
                risk_alerts_json=res["risk_alerts"],
                model_used=res["model_used"],
            )
        )
    return _summary_to_schema(summary)


@router.post("/summary/generate", response_model=AISummaryResponse)
async def regenerate_ai_summary(
    payload: AISummaryGenerateRequest,
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    context = _load_context(db, workspace)
    res = await generate_executive_summary(context, focus_area=payload.focus_area)

    ai_repo = AIRepository(db)
    summary = ai_repo.save_summary(
        AISummary(
            workspace_id=workspace.id,
            focus_area=payload.focus_area,
            headline=res["headline"],
            executive_summary=res["executive_summary"],
            key_wins_json=res["key_wins"],
            risk_alerts_json=res["risk_alerts"],
            model_used=res["model_used"],
        )
    )
    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "ai.summary_generated",
        "ai_summary",
        summary.id,
        {"focus_area": payload.focus_area, "model": res["model_used"]},
    )
    return _summary_to_schema(summary)


@router.get("/recommendations", response_model=List[RecommendationResponse])
def list_recommendations(
    rec_status: Optional[str] = Query(default=None, alias="status"),
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    recs = AIRepository(db).list_recommendations(workspace.id, status=rec_status)
    return [_rec_to_schema(r) for r in recs]


@router.post("/recommendations/generate", response_model=List[RecommendationResponse])
async def generate_recommendations(
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    context = _load_context(db, workspace)
    items = await generate_recommendations_batch(context)

    ai_repo = AIRepository(db)
    created = []
    for item in items:
        rec = GrowthRecommendation(
            workspace_id=workspace.id,
            title=item["title"],
            category=item["category"],
            rationale=item["rationale"],
            action_steps_json=item["action_steps"],
            impact_score=item["impact_score"],
            confidence_score=item["confidence_score"],
            effort_score=item["effort_score"],
            priority_score=item["priority_score"],
            expected_arr_lift=item["expected_arr_lift"],
            status="new",
        )
        ai_repo.add(rec)
        created.append(rec)

    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "ai.recommendations_generated",
        "growth_recommendation",
        None,
        {"count": len(created)},
    )
    return [_rec_to_schema(r) for r in created]


@router.patch("/recommendations/{rec_id}", response_model=RecommendationResponse)
def update_recommendation(
    rec_id: str,
    payload: RecommendationUpdateRequest,
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    ai_repo = AIRepository(db)
    rec = ai_repo.get_recommendation(workspace.id, rec_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")

    rec.status = payload.status
    ai_repo.save(rec)
    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "ai.recommendation_updated",
        "growth_recommendation",
        rec.id,
        {"status": payload.status},
    )
    return _rec_to_schema(rec)


@router.post("/chat")
async def chat_with_analyst(
    payload: ChatRequest,
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    ai_repo = AIRepository(db)

    session = None
    if payload.session_id:
        session = ai_repo.get_chat_session(workspace.id, payload.session_id)
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    else:
        title = payload.message[:54] + ("..." if len(payload.message) > 54 else "")
        session = ai_repo.create_chat_session(workspace.id, actor.id, title=title)
        session = ai_repo.get_chat_session(workspace.id, session.id)

    history = [{"role": m.role, "content": m.content} for m in (session.messages if session else [])]
    user_msg = ai_repo.append_chat_message(
        session, role="user", content=payload.message, model_used="user", tokens_used=len(payload.message.split())
    )

    context = _load_context(db, workspace)
    reply_text, model_used, tokens_used = await answer_growth_analyst(context, history, payload.message)
    assistant_msg = ai_repo.append_chat_message(
        session, role="assistant", content=reply_text, model_used=model_used, tokens_used=tokens_used
    )

    return {
        "session_id": session.id,
        "title": session.title,
        "user_message": ChatMessageResponse.model_validate(user_msg),
        "assistant_message": ChatMessageResponse.model_validate(assistant_msg),
    }


@router.get("/chat/sessions", response_model=List[ChatSessionResponse])
def list_chat_sessions(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    sessions = AIRepository(db).list_chat_sessions(workspace.id, actor.id)
    return [
        ChatSessionResponse(
            id=s.id,
            title=s.title,
            created_at=s.created_at,
            updated_at=s.updated_at,
            messages=[],
        )
        for s in sessions
    ]


@router.get("/chat/sessions/{session_id}", response_model=ChatSessionResponse)
def get_chat_session(
    session_id: str,
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    session = AIRepository(db).get_chat_session(workspace.id, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
    return ChatSessionResponse(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=[ChatMessageResponse.model_validate(m) for m in session.messages],
    )
