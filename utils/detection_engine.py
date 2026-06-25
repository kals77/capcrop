"""Treasury and cybersecurity detection / scoring engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd


def calculate_risk_score(likelihood: int | float, impact: int | float) -> int:
    """Calculate risk score as likelihood × impact."""
    return int(likelihood) * int(impact)


def severity_from_score(score: int | float) -> str:
    """Map numeric risk score to severity label."""
    score = int(score)
    if score <= 4:
        return "Low"
    if score <= 9:
        return "Medium"
    if score <= 15:
        return "High"
    return "Critical"


def calculate_checklist_completion(checklist_df: pd.DataFrame) -> dict[str, Any]:
    """Compute checklist completion metrics."""
    if checklist_df is None or checklist_df.empty:
        return {"overall_pct": 0.0, "by_category": {}, "compliant_count": 0, "total": 0}

    df = checklist_df.copy()
    applicable = df[df["status"] != "Not Applicable"]
    total = len(applicable) if len(applicable) > 0 else len(df)
    compliant = len(applicable[applicable["status"] == "Compliant"]) if len(applicable) > 0 else 0
    overall_pct = round((compliant / total * 100) if total > 0 else 0, 1)

    by_category: dict[str, float] = {}
    for cat in df["category"].unique():
        cat_df = applicable[applicable["category"] == cat] if len(applicable) > 0 else df[df["category"] == cat]
        cat_total = len(cat_df)
        cat_compliant = len(cat_df[cat_df["status"] == "Compliant"])
        by_category[cat] = round((cat_compliant / cat_total * 100) if cat_total > 0 else 0, 1)

    return {
        "overall_pct": overall_pct,
        "by_category": by_category,
        "compliant_count": compliant,
        "total": total,
    }


def calculate_security_posture(
    checklist_df: pd.DataFrame,
    findings_df: pd.DataFrame,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute overall security posture score (0–100)."""
    completion = calculate_checklist_completion(checklist_df)
    checklist_score = completion["overall_pct"]

    if findings_df is None or findings_df.empty:
        finding_penalty = 0
        open_critical = 0
    else:
        open_df = findings_df[findings_df["status"].isin(["Open", "Under Review"])]
        open_critical = len(open_df[open_df["severity"] == "Critical"])
        open_high = len(open_df[open_df["severity"] == "High"])
        open_medium = len(open_df[open_df["severity"] == "Medium"])
        finding_penalty = open_critical * 8 + open_high * 4 + open_medium * 2

    posture = max(0, min(100, round(checklist_score * 0.6 + max(0, 40 - finding_penalty), 1)))
    return {
        "score": posture,
        "checklist_pct": checklist_score,
        "open_critical": open_critical,
        "finding_penalty": finding_penalty,
    }


def detect_round_tripping(
    transactions_df: pd.DataFrame,
    days_window: int = 30,
    tolerance_pct: float = 2.0,
) -> pd.DataFrame:
    """
    Detect suspicious round-tripping fund movements between related accounts.

    Looks for outgoing debits followed by incoming credits of similar amounts
    within the configured time window.
    """
    if transactions_df is None or transactions_df.empty:
        return _empty_round_tripping_df()

    required = {"transaction_id", "transaction_date", "account_id", "counterparty_account_id",
                "transaction_type", "amount"}
    if not required.issubset(set(transactions_df.columns)):
        return _empty_round_tripping_df()

    df = transactions_df.copy()
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["transaction_date", "amount"])

    debits = df[df["transaction_type"].str.lower().isin(["debit", "outgoing", "withdrawal"])].copy()
    credits = df[df["transaction_type"].str.lower().isin(["credit", "incoming", "deposit"])].copy()

    alerts = []
    alert_num = 1
    tolerance = tolerance_pct / 100.0

    for _, out_tx in debits.iterrows():
        mask = (
            (credits["account_id"] == out_tx["counterparty_account_id"])
            & (credits["counterparty_account_id"] == out_tx["account_id"])
            & (credits["transaction_date"] >= out_tx["transaction_date"])
            & (credits["transaction_date"] <= out_tx["transaction_date"] + pd.Timedelta(days=days_window))
        )
        matches = credits[mask]
        for _, in_tx in matches.iterrows():
            amt_diff = abs(in_tx["amount"] - out_tx["amount"]) / max(out_tx["amount"], 1)
            if amt_diff <= tolerance:
                days_between = (in_tx["transaction_date"] - out_tx["transaction_date"]).days
                freq_bonus = 10 if out_tx.get("related_account_flag", "N") == "Y" else 0
                risk = min(100, int(40 + amt_diff * 100 + max(0, 30 - days_between) + freq_bonus))
                alerts.append({
                    "alert_id": f"RT-{alert_num:04d}",
                    "source_account": out_tx["account_id"],
                    "destination_account": out_tx["counterparty_account_id"],
                    "related_return_account": in_tx["account_id"],
                    "outgoing_amount": out_tx["amount"],
                    "incoming_amount": in_tx["amount"],
                    "date_out": out_tx["transaction_date"].strftime("%Y-%m-%d"),
                    "date_returned": in_tx["transaction_date"].strftime("%Y-%m-%d"),
                    "days_between": days_between,
                    "risk_score": risk,
                    "alert_status": "Open",
                    "reviewer_notes": "",
                })
                alert_num += 1

    return pd.DataFrame(alerts) if alerts else _empty_round_tripping_df()


def _empty_round_tripping_df() -> pd.DataFrame:
    return pd.DataFrame(columns=[
        "alert_id", "source_account", "destination_account", "related_return_account",
        "outgoing_amount", "incoming_amount", "date_out", "date_returned", "days_between",
        "risk_score", "alert_status", "reviewer_notes",
    ])


def calculate_bank_charge_variance(
    charges_df: pd.DataFrame,
    charge_threshold_pct: float = 10.0,
    interest_threshold_pct: float = 0.25,
) -> pd.DataFrame:
    """Compare actual vs approved bank charges and interest rates."""
    if charges_df is None or charges_df.empty:
        return _empty_variance_df()

    df = charges_df.copy()
    for col in ["approved_interest_rate", "actual_interest_rate", "approved_bank_charge",
                "actual_bank_charge", "transaction_amount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    rows = []
    for i, row in df.iterrows():
        issues = []
        int_var = abs(row.get("actual_interest_rate", 0) - row.get("approved_interest_rate", 0))
        if row.get("approved_interest_rate", 0) == 0 and row.get("actual_interest_rate", 0) == 0:
            int_var_pct = 0
        else:
            int_var_pct = (int_var / max(row.get("approved_interest_rate", 0.01), 0.01)) * 100

        charge_var = row.get("actual_bank_charge", 0) - row.get("approved_bank_charge", 0)
        charge_var_pct = (charge_var / max(row.get("approved_bank_charge", 0.01), 0.01)) * 100 if charge_var else 0

        if int_var_pct > interest_threshold_pct:
            issues.append("Interest rate mismatch")
        if charge_var_pct > charge_threshold_pct:
            issues.append("Excess bank charges")
        if pd.isna(row.get("approved_interest_rate")) or pd.isna(row.get("approved_bank_charge")):
            issues.append("Missing approved terms")

        variance_amount = charge_var + (int_var / 100 * row.get("transaction_amount", 0))
        status = "Flagged" if issues else "OK"
        rows.append({
            "account_id": row.get("account_id", ""),
            "bank_name": row.get("bank_name", ""),
            "approved_interest_rate": row.get("approved_interest_rate", 0),
            "actual_interest_rate": row.get("actual_interest_rate", 0),
            "approved_bank_charge": row.get("approved_bank_charge", 0),
            "actual_bank_charge": row.get("actual_bank_charge", 0),
            "transaction_amount": row.get("transaction_amount", 0),
            "variance_amount": round(variance_amount, 2),
            "variance_percentage": round(max(abs(charge_var_pct), int_var_pct), 2),
            "status": status,
            "exception_type": "; ".join(issues) if issues else "None",
        })
    return pd.DataFrame(rows)


def _empty_variance_df() -> pd.DataFrame:
    return pd.DataFrame(columns=[
        "account_id", "bank_name", "approved_interest_rate", "actual_interest_rate",
        "approved_bank_charge", "actual_bank_charge", "transaction_amount",
        "variance_amount", "variance_percentage", "status", "exception_type",
    ])


def detect_idle_balances(
    balances_df: pd.DataFrame,
    idle_days_threshold: int = 30,
    idle_balance_threshold: float = 50000,
) -> pd.DataFrame:
    """Flag accounts with excess idle cash beyond operating limits."""
    if balances_df is None or balances_df.empty:
        return _empty_idle_df()

    df = balances_df.copy()
    df["current_balance"] = pd.to_numeric(df["current_balance"], errors="coerce").fillna(0)
    df["minimum_required_balance"] = pd.to_numeric(df.get("minimum_required_balance", 0), errors="coerce").fillna(0)
    df["operating_cash_limit"] = pd.to_numeric(df.get("operating_cash_limit", 0), errors="coerce").fillna(0)
    df["last_transaction_date"] = pd.to_datetime(df["last_transaction_date"], errors="coerce")
    today = pd.Timestamp(datetime.now().date())

    rows = []
    for i, row in df.iterrows():
        idle_days = (today - row["last_transaction_date"]).days if pd.notna(row["last_transaction_date"]) else 999
        excess = max(0, row["current_balance"] - row["operating_cash_limit"])
        if excess > 0 and idle_days >= idle_days_threshold and row["current_balance"] >= idle_balance_threshold:
            if idle_days > 60:
                action = "Escalate to treasury manager"
                risk = "High"
            elif excess > row["operating_cash_limit"]:
                action = "Invest in approved short-term instrument"
                risk = "Medium"
            else:
                action = "Sweep to central account"
                risk = "Medium"
            rows.append({
                "account_id": row.get("account_id", ""),
                "bank": row.get("bank_name", ""),
                "current_balance": row["current_balance"],
                "minimum_required_balance": row["minimum_required_balance"],
                "excess_idle_balance": round(excess, 2),
                "last_transaction_date": row["last_transaction_date"].strftime("%Y-%m-%d") if pd.notna(row["last_transaction_date"]) else "",
                "idle_days": idle_days,
                "suggested_action": action,
                "risk_level": risk,
            })
    return pd.DataFrame(rows) if rows else _empty_idle_df()


def _empty_idle_df() -> pd.DataFrame:
    return pd.DataFrame(columns=[
        "account_id", "bank", "current_balance", "minimum_required_balance",
        "excess_idle_balance", "last_transaction_date", "idle_days",
        "suggested_action", "risk_level",
    ])


def verify_authorized_signatories(
    approvals_df: pd.DataFrame,
    signatories_df: pd.DataFrame,
    tolerance: float = 0.0,
) -> pd.DataFrame:
    """Verify transaction approvers against authorized signatory master data."""
    if approvals_df is None or approvals_df.empty:
        return _empty_signatory_df()

    approvals = approvals_df.copy()
    signatories = signatories_df.copy() if signatories_df is not None and not signatories_df.empty else pd.DataFrame()

    rows = []
    for _, tx in approvals.iterrows():
        exceptions = []
        severity = "Low"
        auth_name = ""
        auth_limit = 0

        if signatories.empty:
            exceptions.append("Missing signatory master data")
            severity = "High"
        else:
            match = signatories[
                (signatories["account_id"] == tx.get("account_id"))
                & (signatories["signatory_id"] == tx.get("approver_id"))
            ]
            if match.empty:
                any_sig = signatories[signatories["signatory_id"] == tx.get("approver_id")]
                if any_sig.empty:
                    exceptions.append("Unauthorized approver")
                    severity = "Critical"
                else:
                    exceptions.append("Mismatch between account and signatory")
                    severity = "High"
            else:
                sig = match.iloc[0]
                auth_name = sig.get("signatory_name", "")
                auth_limit = float(sig.get("approval_limit", 0))
                if str(sig.get("status", "")).lower() == "inactive":
                    exceptions.append("Inactive signatory used")
                    severity = "Critical"
                amt = float(tx.get("transaction_amount", 0))
                if amt > auth_limit + tolerance:
                    exceptions.append("Approver exceeded approval limit")
                    severity = "High" if severity != "Critical" else severity

        if not tx.get("approver_id") or pd.isna(tx.get("approver_id")):
            exceptions.append("Missing approver")
            severity = "High"

        if exceptions:
            rows.append({
                "transaction_id": tx.get("transaction_id", ""),
                "account_id": tx.get("account_id", ""),
                "actual_approver": tx.get("approver_name", ""),
                "authorized_signatory": auth_name,
                "transaction_amount": tx.get("transaction_amount", 0),
                "approval_limit": auth_limit,
                "exception_type": "; ".join(exceptions),
                "severity": severity,
                "review_status": "Open",
            })

    return pd.DataFrame(rows) if rows else _empty_signatory_df()


def _empty_signatory_df() -> pd.DataFrame:
    return pd.DataFrame(columns=[
        "transaction_id", "account_id", "actual_approver", "authorized_signatory",
        "transaction_amount", "approval_limit", "exception_type", "severity", "review_status",
    ])


def generate_alerts(
    findings_df: pd.DataFrame,
    round_tripping_df: pd.DataFrame,
    variance_df: pd.DataFrame,
    idle_df: pd.DataFrame,
    signatory_df: pd.DataFrame,
    settings: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Combine all detection outputs into unified alert feed."""
    settings = settings or {}
    default_owner = settings.get("cyber", {}).get("default_incident_owner", "Unassigned")
    alerts = []
    n = 1

    if findings_df is not None and not findings_df.empty:
        for _, row in findings_df[findings_df["status"].isin(["Open", "Under Review"])].iterrows():
            alerts.append({
                "alert_id": f"ALT-{n:05d}",
                "alert_type": "Cybersecurity",
                "category": row.get("category", ""),
                "severity": row.get("severity", "Medium"),
                "description": row.get("risk_title", ""),
                "affected_entity": row.get("affected_system", ""),
                "amount_exposure": "",
                "date_detected": row.get("detected_date", ""),
                "owner": row.get("owner", default_owner),
                "status": "Open" if row.get("status") == "Open" else "Under Review",
                "recommended_action": row.get("recommended_action", ""),
            })
            n += 1

    if round_tripping_df is not None and not round_tripping_df.empty:
        for _, row in round_tripping_df.iterrows():
            sev = "Critical" if row.get("risk_score", 0) >= 70 else "High" if row.get("risk_score", 0) >= 50 else "Medium"
            alerts.append({
                "alert_id": f"ALT-{n:05d}",
                "alert_type": "Round-Tripping",
                "category": "Treasury",
                "severity": sev,
                "description": f"Suspicious fund movement {row.get('source_account')} → {row.get('destination_account')} → return",
                "affected_entity": row.get("source_account", ""),
                "amount_exposure": row.get("outgoing_amount", ""),
                "date_detected": row.get("date_out", ""),
                "owner": default_owner,
                "status": row.get("alert_status", "Open"),
                "recommended_action": "Investigate circular fund movement and document business purpose",
            })
            n += 1

    if variance_df is not None and not variance_df.empty:
        for _, row in variance_df[variance_df["status"] == "Flagged"].iterrows():
            alerts.append({
                "alert_id": f"ALT-{n:05d}",
                "alert_type": "Bank Charge Variance",
                "category": "Treasury",
                "severity": "High" if row.get("variance_percentage", 0) > 20 else "Medium",
                "description": row.get("exception_type", "Bank charge/interest variance"),
                "affected_entity": row.get("account_id", ""),
                "amount_exposure": row.get("variance_amount", ""),
                "date_detected": datetime.now().strftime("%Y-%m-%d"),
                "owner": default_owner,
                "status": "Open",
                "recommended_action": "Reconcile with sanctioned banking terms",
            })
            n += 1

    if idle_df is not None and not idle_df.empty:
        for _, row in idle_df.iterrows():
            alerts.append({
                "alert_id": f"ALT-{n:05d}",
                "alert_type": "Idle Balance",
                "category": "Treasury",
                "severity": row.get("risk_level", "Medium"),
                "description": f"Excess idle balance ${row.get('excess_idle_balance', 0):,.0f} for {row.get('idle_days', 0)} days",
                "affected_entity": row.get("account_id", ""),
                "amount_exposure": row.get("excess_idle_balance", ""),
                "date_detected": datetime.now().strftime("%Y-%m-%d"),
                "owner": default_owner,
                "status": "Open",
                "recommended_action": row.get("suggested_action", "Review operational cash requirement"),
            })
            n += 1

    if signatory_df is not None and not signatory_df.empty:
        for _, row in signatory_df.iterrows():
            alerts.append({
                "alert_id": f"ALT-{n:05d}",
                "alert_type": "Unauthorized Approver",
                "category": "Treasury",
                "severity": row.get("severity", "High"),
                "description": row.get("exception_type", ""),
                "affected_entity": row.get("transaction_id", ""),
                "amount_exposure": row.get("transaction_amount", ""),
                "date_detected": datetime.now().strftime("%Y-%m-%d"),
                "owner": default_owner,
                "status": row.get("review_status", "Open"),
                "recommended_action": "Validate transaction approver permissions",
            })
            n += 1

    return pd.DataFrame(alerts) if alerts else pd.DataFrame(columns=[
        "alert_id", "alert_type", "category", "severity", "description",
        "affected_entity", "amount_exposure", "date_detected", "owner",
        "status", "recommended_action",
    ])
