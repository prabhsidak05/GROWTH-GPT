import csv
import io
from datetime import date
from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.deps import require_workspace_role
from app.db.engine import get_db
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.api import (
    ChannelMetricResponse,
    CohortRetentionResponse,
    FunnelStageResponse,
    MetricIngestRequest,
    MetricSnapshotResponse,
)
from app.services.analytics_service import compute_kpi_summary

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Analytics & KPIs"])


@router.get("/kpis")
def get_kpis(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    repo = AnalyticsRepository(db)
    snapshots = repo.get_snapshots(workspace.id, limit=24)
    channels = repo.list_channels(workspace.id)
    return compute_kpi_summary(workspace, snapshots, channels)


@router.get("/revenue-timeseries", response_model=List[MetricSnapshotResponse])
def get_revenue_timeseries(
    limit: int = Query(default=12, ge=1, le=36),
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    return AnalyticsRepository(db).get_snapshots(workspace.id, limit=limit)


@router.get("/channels", response_model=List[ChannelMetricResponse])
def get_channels(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    return AnalyticsRepository(db).list_channels(workspace.id)


@router.get("/funnel", response_model=List[FunnelStageResponse])
def get_funnel(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    return AnalyticsRepository(db).list_funnel_stages(workspace.id)


@router.get("/cohorts", response_model=List[CohortRetentionResponse])
def get_cohorts(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    return AnalyticsRepository(db).list_cohorts(workspace.id)


@router.post("/metrics/ingest", response_model=List[MetricSnapshotResponse])
def ingest_metrics(
    payload: MetricIngestRequest,
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    repo = AnalyticsRepository(db)
    ingested = []
    for item in payload.records:
        snap = repo.upsert_snapshot(
            workspace_id=workspace.id,
            period_date=item.period_date,
            mrr=item.mrr,
            arr=round(item.mrr * 12, 2),
            new_mrr=item.new_mrr,
            expansion_mrr=item.expansion_mrr,
            churned_mrr=item.churned_mrr,
            customers=item.customers,
            new_customers=item.new_customers,
            churned_customers=item.churned_customers,
            cac=item.cac,
            ltv=item.ltv,
            pipeline_value=item.pipeline_value,
            win_rate=item.win_rate,
            nps=item.nps,
            source="manual_ingest",
        )
        ingested.append(snap)

    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "metrics.ingested",
        "metric_snapshot",
        None,
        {"count": len(ingested)},
    )
    return ingested


@router.post("/metrics/ingest-csv", response_model=List[MetricSnapshotResponse])
async def ingest_metrics_csv(
    file: UploadFile = File(...),
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV must be UTF-8 encoded")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "period_date" not in reader.fieldnames or "mrr" not in reader.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV requires at least 'period_date' (YYYY-MM-DD) and 'mrr' columns",
        )

    repo = AnalyticsRepository(db)
    ingested = []
    for row in reader:
        try:
            period_date = date.fromisoformat(row["period_date"].strip())
            mrr = float(row["mrr"])
            snap = repo.upsert_snapshot(
                workspace_id=workspace.id,
                period_date=period_date,
                mrr=mrr,
                arr=round(mrr * 12, 2),
                new_mrr=float(row.get("new_mrr") or 0.0),
                expansion_mrr=float(row.get("expansion_mrr") or 0.0),
                churned_mrr=float(row.get("churned_mrr") or 0.0),
                customers=int(float(row.get("customers") or 0)),
                new_customers=int(float(row.get("new_customers") or 0)),
                churned_customers=int(float(row.get("churned_customers") or 0)),
                cac=float(row.get("cac") or 950.0),
                ltv=float(row.get("ltv") or 6500.0),
                pipeline_value=float(row.get("pipeline_value") or mrr * 3.0),
                win_rate=float(row.get("win_rate") or 24.0),
                nps=float(row.get("nps") or 42.0),
                source="csv_upload",
            )
            ingested.append(snap)
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid CSV row: {exc}")

    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "metrics.csv_uploaded",
        "metric_snapshot",
        None,
        {"filename": file.filename, "count": len(ingested)},
    )
    return ingested
