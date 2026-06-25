"""Report generation for CAP AI Monitor."""

from __future__ import annotations

from typing import Any

import pandas as pd

from utils.detection_engine import (
    calculate_checklist_completion,
    calculate_security_posture,
    detect_idle_balances,
    detect_round_tripping,
    generate_alerts,
    calculate_bank_charge_variance,
    verify_authorized_signatories,
)
from utils.excel_utils import export_to_csv, export_to_excel, generate_html_report


REPORT_DEFINITIONS = [
    "Executive Security Posture Report",
    "CISA Checklist Compliance Report",
    "Cybersecurity Risk Findings Report",
    "Treasury Control Exceptions Report",
    "Round-Tripping Investigation Report",
    "Idle Balance Review Report",
    "Unauthorized Approver Exception Report",
]


def _treasury_results(session: dict[str, Any]) -> dict[str, pd.DataFrame]:
    """Run treasury detections from session data."""
    settings = session.get("settings", {})
    t = settings.get("treasury", {})
    rt = detect_round_tripping(
        session.get("bank_transactions"),
        days_window=int(t.get("round_trip_days", 30)),
        tolerance_pct=float(t.get("amount_tolerance_pct", 2.0)),
    )
    var = calculate_bank_charge_variance(
        session.get("bank_charges"),
        charge_threshold_pct=float(t.get("bank_charge_variance_pct", 10.0)),
        interest_threshold_pct=float(t.get("interest_variance_pct", 0.25)),
    )
    idle = detect_idle_balances(
        session.get("account_balances"),
        idle_days_threshold=int(t.get("idle_days_threshold", 30)),
        idle_balance_threshold=float(t.get("idle_balance_threshold", 50000)),
    )
    sig = verify_authorized_signatories(
        session.get("approvals"),
        session.get("signatories"),
        tolerance=float(t.get("approval_limit_tolerance", 0.0)),
    )
    return {"round_tripping": rt, "variance": var, "idle": idle, "signatory": sig}


def build_report(report_name: str, session: dict[str, Any]) -> dict[str, Any]:
    """Build report content for download."""
    checklist = session.get("checklist", pd.DataFrame())
    findings = session.get("findings", pd.DataFrame())
    treasury = _treasury_results(session)
    posture = calculate_security_posture(checklist, findings, session.get("settings"))
    completion = calculate_checklist_completion(checklist)
    alerts = generate_alerts(
        findings, treasury["round_tripping"], treasury["variance"],
        treasury["idle"], treasury["signatory"], session.get("settings"),
    )

    summary = ""
    kpis: dict[str, Any] = {}
    tables: dict[str, pd.DataFrame] = {}

    if report_name == "Executive Security Posture Report":
        summary = "Executive overview of election cybersecurity posture and treasury control status."
        kpis = {
            "Security Posture Score": f"{posture['score']}/100",
            "Checklist Completion": f"{completion['overall_pct']}%",
            "Open Critical Findings": posture["open_critical"],
            "Total Alerts": len(alerts),
        }
        tables = {
            "Department Compliance": session.get("dept_compliance", pd.DataFrame()),
            "Top Alerts": alerts.head(15) if not alerts.empty else alerts,
            "Cyber Findings": findings,
        }

    elif report_name == "CISA Checklist Compliance Report":
        summary = "CISA-aligned election cybersecurity checklist compliance status."
        kpis = {
            "Overall Completion": f"{completion['overall_pct']}%",
            "Compliant Items": completion["compliant_count"],
            "Total Applicable": completion["total"],
        }
        tables = {"Checklist": checklist}
        for cat, pct in completion.get("by_category", {}).items():
            short = cat.split(".")[0] if "." in cat else cat[:20]
            kpis[f"Cat {short}"] = f"{pct}%"

    elif report_name == "Cybersecurity Risk Findings Report":
        summary = "Detailed cybersecurity risk findings for election systems."
        open_f = findings[findings["status"].isin(["Open", "Under Review"])] if not findings.empty else findings
        kpis = {
            "Total Findings": len(findings),
            "Open Findings": len(open_f),
            "Critical": len(findings[findings["severity"] == "Critical"]) if not findings.empty else 0,
        }
        tables = {"Findings": findings}

    elif report_name == "Treasury Control Exceptions Report":
        summary = "Consolidated treasury control exceptions across all monitoring categories."
        kpis = {
            "Round-Tripping Alerts": len(treasury["round_tripping"]),
            "Charge Variances": len(treasury["variance"][treasury["variance"]["status"] == "Flagged"]) if not treasury["variance"].empty else 0,
            "Idle Balances": len(treasury["idle"]),
            "Approver Exceptions": len(treasury["signatory"]),
        }
        tables = {
            "Round-Tripping": treasury["round_tripping"],
            "Bank Charges": treasury["variance"],
            "Idle Balances": treasury["idle"],
            "Signatory Exceptions": treasury["signatory"],
        }

    elif report_name == "Round-Tripping Investigation Report":
        summary = "Investigation report for suspicious circular fund movements."
        kpis = {"Alerts Identified": len(treasury["round_tripping"])}
        tables = {"Round-Tripping Alerts": treasury["round_tripping"]}

    elif report_name == "Idle Balance Review Report":
        summary = "Review of accounts with excess idle balances requiring treasury action."
        kpis = {"Idle Accounts Flagged": len(treasury["idle"])}
        tables = {"Idle Balance Alerts": treasury["idle"]}

    elif report_name == "Unauthorized Approver Exception Report":
        summary = "Exceptions where transaction approvers do not match authorized signatories."
        kpis = {"Exceptions": len(treasury["signatory"])}
        tables = {"Approver Exceptions": treasury["signatory"]}

    else:
        summary = "Report"
        tables = {"Data": pd.DataFrame()}

    recommendations = _recommendations(report_name, posture, completion, treasury, findings)

    return {
        "title": report_name,
        "summary": summary,
        "kpis": kpis,
        "tables": tables,
        "recommendations": recommendations,
        "html": generate_html_report(report_name, summary, kpis, tables),
        "excel": export_to_excel(tables),
    }


def _recommendations(
    report_name: str,
    posture: dict,
    completion: dict,
    treasury: dict,
    findings: pd.DataFrame,
) -> list[str]:
    """Generate key recommendations for report."""
    recs = []
    if posture["score"] < 80:
        recs.append("Prioritize remediation of open critical and high severity findings.")
    if completion["overall_pct"] < 90:
        recs.append("Accelerate CISA checklist items marked 'Not Started' or 'Needs Review'.")
    if not treasury["round_tripping"].empty:
        recs.append("Investigate all round-tripping alerts and document fund movement purpose.")
    if not treasury["idle"].empty:
        recs.append("Execute sweep or investment actions for flagged idle balances.")
    if not treasury["signatory"].empty:
        recs.append("Review and update authorized signatory master data and approval workflows.")
    if findings is not None and not findings.empty:
        crit = findings[(findings["severity"] == "Critical") & (findings["status"] == "Open")]
        if not crit.empty:
            recs.append("Enable MFA for privileged election admin accounts immediately.")
    if not recs:
        recs.append("Maintain current controls and continue periodic monitoring.")
    return recs


def report_download_csv(report_name: str, session: dict[str, Any]) -> bytes:
    """Export primary report table as CSV."""
    report = build_report(report_name, session)
    primary = next(iter(report["tables"].values()), pd.DataFrame())
    return export_to_csv(primary if primary is not None else pd.DataFrame())
