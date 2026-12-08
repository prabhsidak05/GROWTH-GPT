from typing import Any, Generic, List, Optional, Type, TypeVar
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Database-agnostic CRUD repository using standard SQLAlchemy 2.0 queries.
    Works interchangeably across PostgreSQL, MySQL, Supabase, and SQLite.
    """

    def __init__(self, db: Session, model: Type[ModelType]) -> None:
        self.db = db
        self.model = model

    def get(self, entity_id: str) -> Optional[ModelType]:
        return self.db.get(self.model, entity_id)

    def list_by_workspace(
        self,
        workspace_id: str,
        limit: int = 100,
        offset: int = 0,
        order_by: Any = None,
    ) -> List[ModelType]:
        stmt = select(self.model).where(getattr(self.model, "workspace_id") == workspace_id)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        stmt = stmt.offset(offset).limit(limit)
        return list(self.db.scalars(stmt).all())

    def add(self, instance: ModelType, commit: bool = True) -> ModelType:
        self.db.add(instance)
        if commit:
            self.db.commit()
            self.db.refresh(instance)
        else:
            self.db.flush()
        return instance

    def save(self, instance: ModelType, commit: bool = True) -> ModelType:
        self.db.add(instance)
        if commit:
            self.db.commit()
            self.db.refresh(instance)
        return instance

    def delete(self, instance: ModelType, commit: bool = True) -> None:
        self.db.delete(instance)
        if commit:
            self.db.commit()
