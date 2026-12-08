from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CRMIntegration
from app.repositories.base import BaseRepository


class IntegrationRepository(BaseRepository[CRMIntegration]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, CRMIntegration)

    def list_for_workspace(self, workspace_id: str) -> List[CRMIntegration]:
        stmt = (
            select(CRMIntegration)
            .where(CRMIntegration.workspace_id == workspace_id)
            .order_by(CRMIntegration.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_provider(self, workspace_id: str, provider: str) -> Optional[CRMIntegration]:
        stmt = select(CRMIntegration).where(
            CRMIntegration.workspace_id == workspace_id,
            CRMIntegration.provider == provider.lower().strip(),
        )
        return self.db.scalar(stmt)

    def get_for_workspace(self, workspace_id: str, integration_id: str) -> Optional[CRMIntegration]:
        stmt = select(CRMIntegration).where(
            CRMIntegration.workspace_id == workspace_id,
            CRMIntegration.id == integration_id,
        )
        return self.db.scalar(stmt)
