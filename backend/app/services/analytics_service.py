from typing import Any, Dict, List
from app.db.models import ChannelMetric, CohortRetention, FunnelStage, MetricSnapshot, Workspace


def compute_kpi_summary(
    workspace: Workspace,
    snapshots: List[MetricSnapshot],
    channels: List[ChannelMetric],
) -> Dict[str, Any]:
    if not snapshots:
        return {
            "workspace_id": workspace.id,
            "workspace_name": workspace.name,
            "currency": workspace.currency,
            "mrr": 0.0,
            "arr": 0.0,
            "mrr_growth_pct": 0.0,
            "net_revenue_retention_pct": 100.0,
            "logo_churn_pct": 0.0,
            "customers": 0,
            "cac": 0.0,
            "ltv": 0.0,
            "ltv_cac_ratio": 0.0,
            "cac_payback_months": 0.0,
            "pipeline_value": 0.0,
            "win_rate": 0.0,
            "nps": 0.0,
            "target_mrr": workspace.target_mrr,
            "target_attainment_pct": 0.0,
            "total_channel_spend": 0.0,
            "blended_channel_roi_pct": 0.0,
            "latest_period": None,
        }

    latest = snapshots[-1]
    prev = snapshots[-2] if len(snapshots) >= 2 else None

    if prev and prev.mrr > 0:
        mrr_growth_pct = round(((latest.mrr - prev.mrr) / prev.mrr) * 100, 2)
        nrr_pct = round(((prev.mrr + latest.expansion_mrr - latest.churned_mrr) / prev.mrr) * 100, 2)
        logo_churn_pct = round((latest.churned_customers / max(prev.customers, 1)) * 100, 2)
    else:
        mrr_growth_pct = 0.0
        nrr_pct = 100.0
        logo_churn_pct = 0.0

    ltv_cac_ratio = round(latest.ltv / max(latest.cac, 1.0), 2)
    arpa = latest.mrr / max(latest.customers, 1)
    cac_payback_months = round(latest.cac / max(arpa * 0.78, 1.0), 1)
    target_attainment_pct = round((latest.mrr / max(workspace.target_mrr, 1.0)) * 100, 1)

    total_spend = sum(c.spend for c in channels)
    total_channel_rev = sum(c.revenue for c in channels)
    blended_roi = round(((total_channel_rev - total_spend) / max(total_spend, 1.0)) * 100, 1) if total_spend else 0.0

    return {
        "workspace_id": workspace.id,
        "workspace_name": workspace.name,
        "currency": workspace.currency,
        "mrr": round(latest.mrr, 2),
        "arr": round(latest.arr, 2),
        "mrr_growth_pct": mrr_growth_pct,
        "net_revenue_retention_pct": nrr_pct,
        "logo_churn_pct": logo_churn_pct,
        "customers": latest.customers,
        "cac": round(latest.cac, 2),
        "ltv": round(latest.ltv, 2),
        "ltv_cac_ratio": ltv_cac_ratio,
        "cac_payback_months": cac_payback_months,
        "pipeline_value": round(latest.pipeline_value, 2),
        "win_rate": round(latest.win_rate, 1),
        "nps": round(latest.nps, 1),
        "target_mrr": round(workspace.target_mrr, 2),
        "target_attainment_pct": target_attainment_pct,
        "total_channel_spend": round(total_spend, 2),
        "blended_channel_roi_pct": blended_roi,
        "latest_period": latest.period_date.isoformat(),
    }


def build_analytics_context(
    workspace: Workspace,
    snapshots: List[MetricSnapshot],
    channels: List[ChannelMetric],
    funnel: List[FunnelStage],
    cohorts: List[CohortRetention],
) -> Dict[str, Any]:
    kpis = compute_kpi_summary(workspace, snapshots, channels)
    return {
        "workspace": {
            "name": workspace.name,
            "industry": workspace.industry,
            "plan_tier": workspace.plan_tier,
            "currency": workspace.currency,
            "target_mrr": workspace.target_mrr,
        },
        "kpis": kpis,
        "recent_snapshots": [
            {
                "period": s.period_date.isoformat(),
                "mrr": s.mrr,
                "new_mrr": s.new_mrr,
                "expansion_mrr": s.expansion_mrr,
                "churned_mrr": s.churned_mrr,
                "customers": s.customers,
                "cac": s.cac,
                "ltv": s.ltv,
            }
            for s in snapshots[-6:]
        ],
        "channels": [
            {
                "channel": c.channel_name,
                "spend": c.spend,
                "leads": c.leads,
                "conversions": c.conversions,
                "revenue": c.revenue,
                "roi_pct": c.roi_pct,
            }
            for c in channels
        ],
        "funnel": [
            {
                "stage": f.stage_name,
                "count": f.count,
                "conversion_rate": f.conversion_rate,
                "avg_days": f.avg_days_in_stage,
            }
            for f in funnel
        ],
        "latest_cohort": (
            {
                "cohort_month": cohorts[-1].cohort_month,
                "month_1": cohorts[-1].month_1,
                "month_3": cohorts[-1].month_3,
                "month_5": cohorts[-1].month_5,
            }
            if cohorts
            else None
        ),
    }
