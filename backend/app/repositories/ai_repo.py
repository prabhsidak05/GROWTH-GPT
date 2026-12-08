from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.base import utcnow
from app.db.models import AISummary, ChatMessage, ChatSession, GrowthRecommendation
from app.repositories.base import BaseRepository


class AIRepository(BaseRepository[GrowthRecommendation]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, GrowthRecommendation)

    def get_latest_summary(self, workspace_id: str, focus_area: Optional[str] = None) -> Optional[AISummary]:
        stmt = select(AISummary).where(AISummary.workspace_id == workspace_id)
        if focus_area:
            stmt = stmt.where(AISummary.focus_area == focus_area)
        stmt = stmt.order_by(AISummary.generated_at.desc()).limit(1)
        return self.db.scalar(stmt)

    def save_summary(self, summary: AISummary) -> AISummary:
        self.db.add(summary)
        self.db.commit()
        self.db.refresh(summary)
        return summary

    def list_recommendations(
        self, workspace_id: str, status: Optional[str] = None
    ) -> List[GrowthRecommendation]:
        stmt = select(GrowthRecommendation).where(GrowthRecommendation.workspace_id == workspace_id)
        if status:
            stmt = stmt.where(GrowthRecommendation.status == status)
        stmt = stmt.order_by(GrowthRecommendation.priority_score.desc())
        return list(self.db.scalars(stmt).all())

    def get_recommendation(self, workspace_id: str, rec_id: str) -> Optional[GrowthRecommendation]:
        stmt = select(GrowthRecommendation).where(
            GrowthRecommendation.workspace_id == workspace_id,
            GrowthRecommendation.id == rec_id,
        )
        return self.db.scalar(stmt)

    def create_chat_session(self, workspace_id: str, user_id: str, title: str) -> ChatSession:
        session = ChatSession(workspace_id=workspace_id, user_id=user_id, title=title)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def list_chat_sessions(self, workspace_id: str, user_id: str) -> List[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(ChatSession.workspace_id == workspace_id, ChatSession.user_id == user_id)
            .order_by(ChatSession.updated_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_chat_session(self, workspace_id: str, session_id: str) -> Optional[ChatSession]:
        stmt = (
            select(ChatSession)
            .options(joinedload(ChatSession.messages))
            .where(ChatSession.workspace_id == workspace_id, ChatSession.id == session_id)
        )
        return self.db.scalar(stmt)

    def append_chat_message(
        self,
        session: ChatSession,
        role: str,
        content: str,
        model_used: str = "growthgpt-engine",
        tokens_used: int = 0,
    ) -> ChatMessage:
        msg = ChatMessage(
            session_id=session.id,
            role=role,
            content=content,
            model_used=model_used,
            tokens_used=tokens_used,
        )
        session.updated_at = utcnow()
        self.db.add(msg)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(msg)
        return msg
