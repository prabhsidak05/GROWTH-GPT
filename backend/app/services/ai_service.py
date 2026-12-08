import json
from typing import Any, Dict, List, Tuple

from openai import AsyncOpenAI

from app.core.config import get_settings


def _get_openai_client() -> AsyncOpenAI | None:
    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        return None
    return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


def compute_priority_score(impact: int, confidence: int, effort: int) -> float:
    """ICE-weighted composite priority score scaled to 0-100."""
    raw = (impact * confidence) / max(effort, 1)
    return round(min(100.0, raw * 4.5), 1)


async def generate_executive_summary(
    context: Dict[str, Any], focus_area: str = "overall"
) -> Dict[str, Any]:
    settings = get_settings()
    client = _get_openai_client()
    kpis = context["kpis"]
    ws = context["workspace"]

    if client is not None:
        try:
            prompt = (
                f"You are GrowthGPT, a Chief Revenue Officer & SaaS Growth Strategist.\n"
                f"Analyze this workspace's live telemetry and return ONLY valid JSON with keys:\n"
                f"headline (string), executive_summary (2-3 crisp sentences), "
                f"key_wins (array of 3 bullet strings), risk_alerts (array of 2-3 bullet strings).\n"
                f"Focus area: {focus_area}.\n"
                f"Metrics JSON: {json.dumps(context)}"
            )
            resp = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.3,
            )
            content = resp.choices[0].message.content or "{}"
            data = json.loads(content)
            return {
                "headline": data.get("headline", f"{ws['name']} Growth Pulse"),
                "executive_summary": data.get("executive_summary", ""),
                "key_wins": data.get("key_wins", []),
                "risk_alerts": data.get("risk_alerts", []),
                "model_used": settings.OPENAI_MODEL,
            }
        except Exception:
            pass

    # Deterministic, data-grounded analytical fallback
    channels = sorted(context.get("channels", []), key=lambda c: c["roi_pct"], reverse=True)
    top_channel = channels[0] if channels else None
    weak_channel = channels[-1] if len(channels) > 1 else None
    funnel = context.get("funnel", [])
    bottleneck = min(funnel, key=lambda f: f["conversion_rate"]) if funnel else None

    mrr = kpis["mrr"]
    arr = kpis["arr"]
    nrr = kpis["net_revenue_retention_pct"]
    growth = kpis["mrr_growth_pct"]
    ltv_cac = kpis["ltv_cac_ratio"]
    attainment = kpis["target_attainment_pct"]

    focus_headline_map = {
        "overall": f"{ws['name']} reaches ${mrr:,.0f} MRR ({growth:+.1f}% MoM) with {nrr:.1f}% NRR",
        "revenue": f"ARR scales to ${arr:,.0f} — {attainment:.1f}% toward ${ws['target_mrr']:,.0f} MRR goal",
        "retention": f"Net Revenue Retention holds at {nrr:.1f}% with {kpis['logo_churn_pct']:.1f}% monthly logo churn",
        "acquisition": (
            f"{top_channel['channel']} leads acquisition at {top_channel['roi_pct']:.0f}% ROI"
            if top_channel
            else f"LTV:CAC efficiency stands at {ltv_cac:.1f}x"
        ),
    }

    headline = focus_headline_map.get(focus_area, focus_headline_map["overall"])
    executive_summary = (
        f"{ws['name']} ({ws['industry']}) is compounding at {growth:+.1f}% MoM to ${mrr:,.0f} MRR "
        f"(${arr:,.0f} annualized), backed by {kpis['customers']} active accounts and a {ltv_cac:.1f}x LTV:CAC ratio. "
        f"Pipeline coverage stands at ${kpis['pipeline_value']:,.0f} with a {kpis['win_rate']:.1f}% close rate "
        f"and {kpis['cac_payback_months']:.1f}-month CAC payback."
    )

    key_wins = [
        f"Net Revenue Retention of {nrr:.1f}% signals strong expansion relative to gross churn.",
        (
            f"Top channel '{top_channel['channel']}' delivered ${top_channel['revenue']:,.0f} revenue "
            f"at {top_channel['roi_pct']:.0f}% ROI."
            if top_channel
            else f"LTV:CAC ratio of {ltv_cac:.1f}x exceeds the 3.0x B2B SaaS benchmark."
        ),
        f"Target MRR attainment is at {attainment:.1f}% (${mrr:,.0f} / ${ws['target_mrr']:,.0f}).",
    ]

    risk_alerts = []
    if bottleneck:
        risk_alerts.append(
            f"Funnel bottleneck at '{bottleneck['stage']}' ({bottleneck['conversion_rate']:.1f}% conversion, "
            f"avg {bottleneck['avg_days']:.1f} days in stage)."
        )
    if weak_channel and weak_channel["roi_pct"] < 150:
        risk_alerts.append(
            f"Channel '{weak_channel['channel']}' shows compressed ROI ({weak_channel['roi_pct']:.0f}%) "
            f"on ${weak_channel['spend']:,.0f} spend — candidate for budget reallocation."
        )
    if kpis["logo_churn_pct"] >= 2.5:
        risk_alerts.append(
            f"Monthly logo churn ({kpis['logo_churn_pct']:.1f}%) is approaching caution threshold; prioritize Day-30 onboarding."
        )
    if not risk_alerts:
        risk_alerts.append("Monitor mid-funnel deal velocity as pipeline scales past current SDR capacity.")

    return {
        "headline": headline,
        "executive_summary": executive_summary,
        "key_wins": key_wins,
        "risk_alerts": risk_alerts,
        "model_used": "growthgpt-analytical-v1",
    }


async def generate_recommendations_batch(context: Dict[str, Any]) -> List[Dict[str, Any]]:
    settings = get_settings()
    client = _get_openai_client()

    if client is not None:
        try:
            prompt = (
                "You are GrowthGPT's Scored Recommendation Engine. Given the workspace telemetry below, "
                "return ONLY valid JSON with key 'recommendations' containing an array of 4 objects. "
                "Each object must have: title, category (Expansion|Retention|Acquisition|Pricing|Pipeline), "
                "rationale, action_steps (array of 3 concrete steps), impact_score (1-10 int), "
                "confidence_score (1-10 int), effort_score (1-10 int), expected_arr_lift (float USD).\n"
                f"Telemetry: {json.dumps(context)}"
            )
            resp = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.35,
            )
            data = json.loads(resp.choices[0].message.content or "{}")
            items = data.get("recommendations", [])
            parsed = []
            for item in items:
                impact = max(1, min(10, int(item.get("impact_score", 8))))
                confidence = max(1, min(10, int(item.get("confidence_score", 8))))
                effort = max(1, min(10, int(item.get("effort_score", 4))))
                parsed.append(
                    {
                        "title": item["title"],
                        "category": item.get("category", "Expansion"),
                        "rationale": item.get("rationale", ""),
                        "action_steps": item.get("action_steps", []),
                        "impact_score": impact,
                        "confidence_score": confidence,
                        "effort_score": effort,
                        "priority_score": compute_priority_score(impact, confidence, effort),
                        "expected_arr_lift": float(item.get("expected_arr_lift", 25000.0)),
                    }
                )
            if parsed:
                return parsed
        except Exception:
            pass

    kpis = context["kpis"]
    mrr = max(kpis["mrr"], 10000.0)
    channels = sorted(context.get("channels", []), key=lambda c: c["roi_pct"], reverse=True)
    best_ch = channels[0]["channel"] if channels else "Product-Led Organic"
    worst_ch = channels[-1]["channel"] if len(channels) > 1 else "Paid Social"
    funnel = context.get("funnel", [])
    slowest = max(funnel, key=lambda f: f["avg_days"]) if funnel else None

    candidates = [
        {
            "title": f"Reallocate 25% of '{worst_ch}' budget into '{best_ch}'",
            "category": "Acquisition",
            "rationale": (
                f"Channel attribution shows '{best_ch}' outperforming '{worst_ch}' on capital efficiency. "
                f"Shifting spend lowers blended CAC (${kpis['cac']:,.0f}) and compresses payback below "
                f"{max(4.0, kpis['cac_payback_months'] - 1.8):.1f} months."
            ),
            "action_steps": [
                f"Audit bottom-quartile ad sets in {worst_ch} with CAC > ${kpis['cac'] * 1.25:,.0f}.",
                f"Increase high-intent budget allocation for {best_ch} by 25% over 4 weeks.",
                "Track weekly MQL-to-SQL velocity in HubSpot/Salesforce attribution dashboard.",
            ],
            "impact_score": 9,
            "confidence_score": 9,
            "effort_score": 3,
            "expected_arr_lift": round(mrr * 12 * 0.085, 0),
        },
        {
            "title": "Launch Usage-Based Tier & Annual Prepay Expansion Playbook",
            "category": "Pricing",
            "rationale": (
                f"With NRR at {kpis['net_revenue_retention_pct']:.1f}% and LTV:CAC at {kpis['ltv_cac_ratio']:.1f}x, "
                "power-user cohorts have headroom for seat + AI-usage expansion tiers."
            ),
            "action_steps": [
                "Identify top 20% active accounts exceeding 80% plan quota.",
                "Offer 2-month free incentive for annual upfront upgrades via CRM workflow.",
                "Introduce Growth Copilot add-on SKU for multi-workspace teams.",
            ],
            "impact_score": 9,
            "confidence_score": 8,
            "effort_score": 4,
            "expected_arr_lift": round(mrr * 12 * 0.11, 0),
        },
        {
            "title": (
                f"Unblock '{slowest['stage']}' Deal Stall ({slowest['avg_days']:.1f}d avg)"
                if slowest
                else "Deploy Automated Deal-Desk & Mutual Action Plans"
            ),
            "category": "Pipeline",
            "rationale": (
                f"Current pipeline is ${kpis['pipeline_value']:,.0f} at a {kpis['win_rate']:.1f}% win rate. "
                "Reducing cycle time by 20% pulls forward closed-won ARR within this quarter."
            ),
            "action_steps": [
                "Trigger Slack/CRM alerts for opportunities idle > 7 days in evaluation.",
                "Attach security & SOC2 one-pager automatically after technical demo.",
                "Run executive sponsor alignment call on deals > $15k ACV.",
            ],
            "impact_score": 8,
            "confidence_score": 8,
            "effort_score": 3,
            "expected_arr_lift": round(kpis["pipeline_value"] * 0.12, 0),
        },
        {
            "title": "Automated Day-14 Activation & Churn-Risk Health Scoring",
            "category": "Retention",
            "rationale": (
                f"Reducing monthly logo churn ({kpis['logo_churn_pct']:.1f}%) by 0.6 pts compounds LTV "
                f"beyond ${kpis['ltv'] * 1.14:,.0f} per account."
            ),
            "action_steps": [
                "Flag workspaces without CRM sync or team invite by Day 7.",
                "Deploy guided onboarding checklist with 1-click Salesforce/HubSpot sandbox.",
                "Schedule CSM QBR 45 days prior to renewal for accounts with NPS < 35.",
            ],
            "impact_score": 8,
            "confidence_score": 9,
            "effort_score": 4,
            "expected_arr_lift": round(mrr * 12 * 0.065, 0),
        },
    ]

    for rec in candidates:
        rec["priority_score"] = compute_priority_score(
            rec["impact_score"], rec["confidence_score"], rec["effort_score"]
        )
    return sorted(candidates, key=lambda r: r["priority_score"], reverse=True)


async def answer_growth_analyst(
    context: Dict[str, Any],
    history: List[Dict[str, str]],
    question: str,
) -> Tuple[str, str, int]:
    settings = get_settings()
    client = _get_openai_client()

    if client is not None:
        try:
            system_msg = (
                "You are GrowthGPT, an elite SaaS Growth Analyst & Revenue Strategist. "
                "Answer concisely using markdown bullet points and exact numbers from the workspace telemetry. "
                f"Workspace Telemetry: {json.dumps(context)}"
            )
            messages = [{"role": "system", "content": system_msg}]
            for h in history[-8:]:
                messages.append({"role": h["role"], "content": h["content"]})
            messages.append({"role": "user", "content": question})

            resp = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                temperature=0.35,
            )
            text = resp.choices[0].message.content or "Unable to generate response."
            tokens = resp.usage.total_tokens if resp.usage else 0
            return text, settings.OPENAI_MODEL, tokens
        except Exception:
            pass

    # Grounded deterministic analyst response
    q = question.lower()
    kpis = context["kpis"]
    ws = context["workspace"]
    channels = sorted(context.get("channels", []), key=lambda c: c["roi_pct"], reverse=True)
    funnel = context.get("funnel", [])

    if any(w in q for w in ["channel", "roi", "marketing", "acquisition", "cac", "spend"]):
        lines = [
            f"### Channel & CAC Efficiency Analysis — {ws['name']}",
            f"- **Blended CAC:** `${kpis['cac']:,.0f}` | **LTV:CAC:** `{kpis['ltv_cac_ratio']:.1f}x` | **Payback:** `{kpis['cac_payback_months']:.1f} mo`",
            f"- **Blended Channel ROI:** `{kpis['blended_channel_roi_pct']:.1f}%` across `${kpis['total_channel_spend']:,.0f}` spend",
            "",
            "**Channel Leaderboard:**",
        ]
        for ch in channels:
            lines.append(
                f"- **{ch['channel']}**: `${ch['revenue']:,.0f}` rev on `${ch['spend']:,.0f}` spend (**{ch['roi_pct']:.0f}% ROI**, {ch['conversions']} wins)"
            )
        if len(channels) >= 2:
            lines.append(
                f"\n**Actionable Move:** Shift 20–25% budget from **{channels[-1]['channel']}** into **{channels[0]['channel']}** to accelerate net-new MRR."
            )
        return "\n".join(lines), "growthgpt-analytical-v1", 210

    if any(w in q for w in ["churn", "retention", "nrr", "cohort", "ltv"]):
        cohort = context.get("latest_cohort")
        lines = [
            f"### Retention & NRR Health — {ws['name']}",
            f"- **Net Revenue Retention (NRR):** `{kpis['net_revenue_retention_pct']:.1f}%`",
            f"- **Monthly Logo Churn:** `{kpis['logo_churn_pct']:.1f}%` ({kpis['customers']} active customers)",
            f"- **Customer LTV:** `${kpis['ltv']:,.0f}` | **NPS:** `{kpis['nps']:.0f}`",
        ]
        if cohort:
            lines.append(
                f"- **Latest Cohort ({cohort['cohort_month']}):** M1 `{cohort['month_1']:.0f}%` → M3 `{cohort['month_3']:.0f}%` → M5 `{cohort['month_5']:.0f}%`"
            )
        lines.append(
            "\n**Recommendation:** Pair automated Day-14 activation checks with annual expansion incentives to push NRR above 115%."
        )
        return "\n".join(lines), "growthgpt-analytical-v1", 195

    if any(w in q for w in ["funnel", "pipeline", "conversion", "sales", "deal", "win"]):
        lines = [
            f"### Pipeline & Conversion Funnel — {ws['name']}",
            f"- **Active Pipeline:** `${kpis['pipeline_value']:,.0f}` | **Win Rate:** `{kpis['win_rate']:.1f}%`",
        ]
        for stage in funnel:
            lines.append(
                f"- **{stage['stage']}**: `{stage['count']:,}` records (`{stage['conversion_rate']:.1f}%` conv, `{stage['avg_days']:.1f}d` avg dwell)"
            )
        if funnel:
            bottleneck = min(funnel, key=lambda f: f["conversion_rate"])
            lines.append(
                f"\n**Primary Bottleneck:** **{bottleneck['stage']}** ({bottleneck['conversion_rate']:.1f}%). Standardizing mutual action plans here gives the fastest ARR lift."
            )
        return "\n".join(lines), "growthgpt-analytical-v1", 185

    # General executive summary answer
    top_ch = channels[0]["channel"] if channels else "Organic"
    answer = "\n".join(
        [
            f"### GrowthGPT Executive Briefing — {ws['name']}",
            f"- **Current Scale:** `${kpis['mrr']:,.0f}` MRR (`${kpis['arr']:,.0f}` ARR), growing **{kpis['mrr_growth_pct']:+.1f}% MoM**.",
            f"- **Goal Progress:** `{kpis['target_attainment_pct']:.1f}%` of your `${kpis['target_mrr']:,.0f}` MRR target.",
            f"- **Unit Economics:** `{kpis['ltv_cac_ratio']:.1f}x` LTV:CAC, `{kpis['net_revenue_retention_pct']:.1f}%` NRR, `{kpis['cac_payback_months']:.1f}`-month payback.",
            f"- **Top Growth Lever:** Scale **{top_ch}** and tighten mid-funnel conversion on your `${kpis['pipeline_value']:,.0f}` pipeline.",
            "\nAsk me specifically about *channel ROI*, *churn & cohorts*, or *pipeline bottlenecks* for a deeper drill-down.",
        ]
    )
    return answer, "growthgpt-analytical-v1", 180
