from datetime import date, datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import (
    AISummary,
    AuditLog,
    CRMIntegration,
    ChannelMetric,
    ChatMessage,
    ChatSession,
    CohortRetention,
    FunnelStage,
    GrowthRecommendation,
    MetricSnapshot,
    User,
    Workspace,
    WorkspaceMember,
)
from app.services.ai_service import compute_priority_score


def seed_workspace_metrics(db: Session, workspace: Workspace, scale: float = 1.0) -> None:
    """Populate realistic 12-month SaaS telemetry for a workspace."""
    base_date = date(2026, 1, 1)
    mrr = round(92000.0 * scale, 2)
    customers = int(148 * scale)

    for i in range(12):
        month = (base_date.month - 1 + i) % 12 + 1
        year = base_date.year + (base_date.month - 1 + i) // 12
        period = date(year, month, 1)

        new_mrr = round((9200 + i * 950) * scale, 2)
        expansion_mrr = round((3400 + i * 480) * scale, 2)
        churned_mrr = round((2600 + (i % 3) * 320) * scale, 2)
        if i > 0:
            mrr = round(mrr + new_mrr + expansion_mrr - churned_mrr, 2)
            customers = max(20, customers + int((9 + i % 4) * scale) - int(2 * scale))

        db.add(
            MetricSnapshot(
                workspace_id=workspace.id,
                period_date=period,
                mrr=mrr,
                arr=round(mrr * 12, 2),
                new_mrr=new_mrr,
                expansion_mrr=expansion_mrr,
                churned_mrr=churned_mrr,
                customers=customers,
                new_customers=max(3, int((10 + i % 4) * scale)),
                churned_customers=max(1, int(2 * scale)),
                cac=round(1180.0 - i * 18.0, 2),
                ltv=round(6850.0 + i * 145.0, 2),
                pipeline_value=round(mrr * 3.4, 2),
                win_rate=round(23.5 + i * 0.45, 1),
                nps=round(41.0 + i * 0.8, 1),
                source="crm+billing",
            )
        )

    channels = [
        ("Product-Led Organic", 4200.0 * scale, int(680 * scale), int(250 * scale), int(44 * scale), 158400.0 * scale),
        ("HubSpot Inbound SEO", 6400.0 * scale, int(510 * scale), int(185 * scale), int(31 * scale), 114200.0 * scale),
        ("Outbound Enterprise", 11800.0 * scale, int(210 * scale), int(92 * scale), int(19 * scale), 146000.0 * scale),
        ("Paid Search (SEM)", 9500.0 * scale, int(340 * scale), int(112 * scale), int(14 * scale), 48900.0 * scale),
        ("Partner Referrals", 2400.0 * scale, int(125 * scale), int(74 * scale), int(16 * scale), 76800.0 * scale),
    ]
    for name, spend, leads, ql, conv, rev in channels:
        roi = round(((rev - spend) / max(spend, 1.0)) * 100, 1)
        db.add(
            ChannelMetric(
                workspace_id=workspace.id,
                channel_name=name,
                spend=round(spend, 2),
                leads=leads,
                qualified_leads=ql,
                conversions=conv,
                revenue=round(rev, 2),
                roi_pct=roi,
                period_label="Q4 2026",
            )
        )

    funnel_stages = [
        ("Website & PLG Signups", 1, int(4200 * scale), 100.0, 1.2),
        ("Marketing Qualified (MQL)", 2, int(1680 * scale), 40.0, 3.1),
        ("Sales Qualified (SQL)", 3, int(672 * scale), 40.0, 6.4),
        ("Security & Proposal", 4, int(310 * scale), 46.1, 11.8),
        ("Closed Won", 5, int(118 * scale), 38.1, 4.5),
    ]
    for stage_name, order, count, conv_rate, avg_days in funnel_stages:
        db.add(
            FunnelStage(
                workspace_id=workspace.id,
                stage_name=stage_name,
                stage_order=order,
                count=count,
                conversion_rate=conv_rate,
                avg_days_in_stage=avg_days,
            )
        )

    cohorts = [
        ("2026-07", 100.0, 96.4, 93.1, 91.5, 90.2, 89.4),
        ("2026-08", 100.0, 97.0, 94.2, 92.6, 91.4, 0.0),
        ("2026-09", 100.0, 97.4, 95.1, 93.8, 0.0, 0.0),
        ("2026-10", 100.0, 97.8, 95.8, 0.0, 0.0, 0.0),
        ("2026-11", 100.0, 98.2, 0.0, 0.0, 0.0, 0.0),
    ]
    for cm, m0, m1, m2, m3, m4, m5 in cohorts:
        db.add(
            CohortRetention(
                workspace_id=workspace.id,
                cohort_month=cm,
                month_0=m0,
                month_1=m1,
                month_2=m2,
                month_3=m3,
                month_4=m4,
                month_5=m5,
            )
        )

    db.add(
        AISummary(
            workspace_id=workspace.id,
            focus_area="overall",
            headline=f"{workspace.name} scales past ${mrr:,.0f} MRR with accelerating NRR",
            executive_summary=(
                f"{workspace.name} delivered steady MoM compounding over 12 months to reach ${mrr:,.0f} MRR "
                f"(${mrr * 12:,.0f} ARR). Organic PLG and Partner Referrals remain your highest-margin acquisition "
                "engines, while Security & Proposal dwell time (11.8d) is the highest-leverage pipeline bottleneck."
            ),
            key_wins_json=[
                "Product-Led Organic and Partner Referrals both exceed 3,000% annualized channel ROI.",
                "Cohort retention improved by +180 bps from July to November cohorts.",
                "LTV:CAC ratio strengthened above 8.0x as CAC compressed via inbound automation.",
            ],
            risk_alerts_json=[
                "Paid Search (SEM) trails blended efficiency and warrants bid-cap tightening.",
                "Mid-market opportunities spend an average of 11.8 days in Security & Proposal review.",
            ],
            model_used="growthgpt-analytical-v1",
        )
    )

    recs = [
        (
            "Shift 25% of Paid Search (SEM) budget into Product-Led Organic & Partner Co-Marketing",
            "Acquisition",
            "SEM delivers lower ROI relative to Organic PLG and Partner Referrals. Reallocating spend lowers blended CAC while increasing qualified pipeline.",
            [
                "Pause non-branded SEM keywords with CAC > $1,650.",
                "Fund 2 technical comparison landing pages + partner webinar series.",
                "Measure SQL conversion lift over 30-day cohort window.",
            ],
            9,
            9,
            3,
            round(mrr * 12 * 0.09, 0),
        ),
        (
            "Automate Security & Procurement Pack to Cut Proposal Dwell Time by 35%",
            "Pipeline",
            "Deals spend 11.8 days on average in Security & Proposal—nearly 2x other stages. Pre-packaging SOC2 & DPA accelerates closes.",
            [
                "Embed self-serve Trust Center link inside Salesforce/HubSpot proposal templates.",
                "Trigger Slack escalation when stage age exceeds 7 days.",
                "Require mutual action plan sign-off at SQL handoff.",
            ],
            9,
            8,
            3,
            round(mrr * 12 * 0.075, 0),
        ),
        (
            "Introduce Annual Prepay + AI Copilot Seat Expansion Tier",
            "Pricing",
            "High NRR and rising NPS indicate strong willingness-to-pay for multi-workspace AI intelligence.",
            [
                "Target top 25% power-user accounts for annual upgrade with 15% prepay discount.",
                "Bundle automated CRM sync + executive briefs into Growth Pro SKU.",
                "Track expansion MRR velocity weekly.",
            ],
            8,
            8,
            4,
            round(mrr * 12 * 0.11, 0),
        ),
    ]
    for title, cat, rationale, steps, imp, conf, eff, lift in recs:
        db.add(
            GrowthRecommendation(
                workspace_id=workspace.id,
                title=title,
                category=cat,
                rationale=rationale,
                action_steps_json=steps,
                impact_score=imp,
                confidence_score=conf,
                effort_score=eff,
                priority_score=compute_priority_score(imp, conf, eff),
                expected_arr_lift=lift,
                status="new",
            )
        )


def seed_demo_data(db: Session) -> None:
    """Idempotently seed demo multi-tenant workspaces, RBAC users, integrations, and telemetry."""
    existing_user = db.scalar(select(User).where(User.email == "alex@growthgpt.io"))
    if existing_user is not None:
        return

    owner_user = User(
        email="alex@growthgpt.io",
        full_name="Alex Rivera",
        password_hash=hash_password("GrowthGPT2026!"),
        auth_provider="email",
    )
    analyst_user = User(
        email="maya@growthgpt.io",
        full_name="Maya Chen",
        password_hash=hash_password("GrowthGPT2026!"),
        auth_provider="email",
    )
    viewer_user = User(
        email="jordan@growthgpt.io",
        full_name="Jordan Patel",
        password_hash=hash_password("GrowthGPT2026!"),
        auth_provider="email",
    )
    db.add_all([owner_user, analyst_user, viewer_user])
    db.flush()

    ws_acme = Workspace(
        name="Acme Cloud AI",
        slug="acme-cloud-ai",
        industry="B2B AI Infrastructure",
        plan_tier="enterprise",
        currency="USD",
        target_mrr=250000.0,
    )
    ws_finpulse = Workspace(
        name="FinPulse Analytics",
        slug="finpulse-analytics",
        industry="FinTech SaaS",
        plan_tier="growth",
        currency="USD",
        target_mrr=120000.0,
    )
    db.add_all([ws_acme, ws_finpulse])
    db.flush()

    db.add_all(
        [
            WorkspaceMember(workspace_id=ws_acme.id, user_id=owner_user.id, role="owner"),
            WorkspaceMember(workspace_id=ws_acme.id, user_id=analyst_user.id, role="analyst"),
            WorkspaceMember(workspace_id=ws_acme.id, user_id=viewer_user.id, role="viewer"),
            WorkspaceMember(workspace_id=ws_finpulse.id, user_id=owner_user.id, role="admin"),
            WorkspaceMember(workspace_id=ws_finpulse.id, user_id=analyst_user.id, role="owner"),
        ]
    )

    seed_workspace_metrics(db, ws_acme, scale=1.0)
    seed_workspace_metrics(db, ws_finpulse, scale=0.58)

    now = datetime.now(timezone.utc)
    db.add_all(
        [
            CRMIntegration(
                workspace_id=ws_acme.id,
                provider="hubspot",
                status="connected",
                external_account_id="HS-4829104",
                external_account_name="Acme Cloud Growth Portal",
                access_token_masked="hs_sbx_...9f2a1c",
                refresh_token_present=True,
                scopes=["crm.objects.deals.read", "crm.objects.contacts.read", "analytics.read"],
                synced_records=1420,
                last_synced_at=now - timedelta(hours=2),
                metadata_json={"hub_domain": "app.hubspot.com", "mode": "sandbox"},
            ),
            CRMIntegration(
                workspace_id=ws_acme.id,
                provider="salesforce",
                status="connected",
                external_account_id="00D8A000004ACME",
                external_account_name="Acme Enterprise Sales Cloud",
                access_token_masked="sf_sbx_...4c7e91",
                refresh_token_present=True,
                scopes=["api", "refresh_token", "offline_access"],
                synced_records=864,
                last_synced_at=now - timedelta(hours=4),
                metadata_json={"instance_url": "https://acme-ai.my.salesforce.com", "mode": "sandbox"},
            ),
        ]
    )

    chat_session = ChatSession(
        workspace_id=ws_acme.id,
        user_id=owner_user.id,
        title="Q4 Board Prep — Efficiency & Pipeline",
    )
    db.add(chat_session)
    db.flush()

    db.add_all(
        [
            ChatMessage(
                session_id=chat_session.id,
                role="user",
                content="Where is our biggest lever to hit $250k MRR next quarter?",
                model_used="user",
                tokens_used=14,
            ),
            ChatMessage(
                session_id=chat_session.id,
                role="assistant",
                content=(
                    "### Fast Path to $250k MRR — Acme Cloud AI\n"
                    "- **Reallocate Paid Search → Organic PLG & Partners:** Shifting 25% of SEM spend unlocks higher-ROI pipeline while lowering CAC.\n"
                    "- **Unblock Security & Proposal Stage:** Cutting the `11.8d` dwell time by 35% pulls forward closed-won enterprise ARR.\n"
                    "- **Annual Expansion SKU:** Your rising NRR and cohort retention support bundling AI Copilot seats into an annual tier."
                ),
                model_used="growthgpt-analytical-v1",
                tokens_used=165,
            ),
        ]
    )

    db.add(
        AuditLog(
            workspace_id=ws_acme.id,
            user_id=owner_user.id,
            action="workspace.initialized",
            resource_type="workspace",
            resource_id=ws_acme.id,
            details_json={"seeded": True, "integrations": ["hubspot", "salesforce"]},
        )
    )
    db.commit()
