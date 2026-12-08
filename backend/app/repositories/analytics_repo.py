from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ChannelMetric, CohortRetention, FunnelStage, MetricSnapshot
from app.repositories.base import BaseRepository


class AnalyticsRepository(BaseRepository[MetricSnapshot]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, MetricSnapshot)

    def get_snapshots(self, workspace_id: str, limit: int = 24) -> List[MetricSnapshot]:
        stmt = (
            select(MetricSnapshot)
            .where(MetricSnapshot.workspace_id == workspace_id)
            .order_by(MetricSnapshot.period_date.asc())
        )
        rows = list(self.db.scalars(stmt).all())
        return rows[-limit:] if len(rows) > limit else rows

    def get_latest_snapshot(self, workspace_id: str) -> Optional[MetricSnapshot]:
        stmt = (
            select(MetricSnapshot)
            .where(MetricSnapshot.workspace_id == workspace_id)
            .order_by(MetricSnapshot.period_date.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def upsert_snapshot(self, workspace_id: str, period_date: date, **fields) -> MetricSnapshot:
        stmt = select(MetricSnapshot).where(
            MetricSnapshot.workspace_id == workspace_id,
            MetricSnapshot.period_date == period_date,
        )
        existing = self.db.scalar(stmt)
        if existing is not None:
            for key, value in fields.items():
                setattr(existing, key, value)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        snapshot = MetricSnapshot(workspace_id=workspace_id, period_date=period_date, **fields)
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def list_channels(self, workspace_id: str) -> List[ChannelMetric]:
        stmt = (
            select(ChannelMetric)
            .where(ChannelMetric.workspace_id == workspace_id)
            .order_by(ChannelMetric.revenue.desc())
        )
        return list(self.db.scalars(stmt).all())

    def list_funnel_stages(self, workspace_id: str) -> List[FunnelStage]:
        stmt = (
            select(FunnelStage)
            .where(FunnelStage.workspace_id == workspace_id)
            .order_by(FunnelStage.stage_order.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_cohorts(self, workspace_id: str) -> List[CohortRetention]:
        stmt = (
            select(CohortRetention)
            .where(CohortRetention.workspace_id == workspace_id)
            .order_by(CohortRetention.cohort_month.asc())
        )
        return list(self.db.scalars(stmt).all())
