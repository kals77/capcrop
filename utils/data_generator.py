"""Sample data generation and checklist initialization for CAP AI Monitor."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Checklist template (CISA-aligned election security controls)
# ---------------------------------------------------------------------------

CHECKLIST_TEMPLATE: list[dict[str, Any]] = [
    # A. Governance & Risk Management
    {"category": "A. Governance & Risk Management", "item": "Election cybersecurity policy documented", "risk_level": "High"},
    {"category": "A. Governance & Risk Management", "item": "Risk assessment completed", "risk_level": "High"},
    {"category": "A. Governance & Risk Management", "item": "Incident response plan approved", "risk_level": "Critical"},
    {"category": "A. Governance & Risk Management", "item": "Business continuity plan tested", "risk_level": "Medium"},
    {"category": "A. Governance & Risk Management", "item": "Vendor security review completed", "risk_level": "High"},
    # B. Identity & Access Management
    {"category": "B. Identity & Access Management", "item": "Multi-factor authentication enabled", "risk_level": "Critical"},
    {"category": "B. Identity & Access Management", "item": "Privileged access reviewed", "risk_level": "High"},
    {"category": "B. Identity & Access Management", "item": "Strong password policy enforced", "risk_level": "Medium"},
    {"category": "B. Identity & Access Management", "item": "Former employee accounts disabled", "risk_level": "High"},
    {"category": "B. Identity & Access Management", "item": "Role-based access controls implemented", "risk_level": "High"},
    # C. Network & Infrastructure Security
    {"category": "C. Network & Infrastructure Security", "item": "Firewall rules reviewed", "risk_level": "High"},
    {"category": "C. Network & Infrastructure Security", "item": "Network segmentation enabled", "risk_level": "High"},
    {"category": "C. Network & Infrastructure Security", "item": "Endpoint protection active", "risk_level": "Critical"},
    {"category": "C. Network & Infrastructure Security", "item": "Security patches up to date", "risk_level": "High"},
    {"category": "C. Network & Infrastructure Security", "item": "Secure remote access configured", "risk_level": "Medium"},
    # D. Election System Protection
    {"category": "D. Election System Protection", "item": "Voting systems asset inventory maintained", "risk_level": "Medium"},
    {"category": "D. Election System Protection", "item": "Election management systems isolated", "risk_level": "Critical"},
    {"category": "D. Election System Protection", "item": "Backup procedures tested", "risk_level": "High"},
    {"category": "D. Election System Protection", "item": "Physical security controls verified", "risk_level": "Medium"},
    {"category": "D. Election System Protection", "item": "Chain-of-custody process documented", "risk_level": "High"},
    # E. Monitoring & Incident Response
    {"category": "E. Monitoring & Incident Response", "item": "Security logs collected", "risk_level": "High"},
    {"category": "E. Monitoring & Incident Response", "item": "SIEM monitoring enabled", "risk_level": "High"},
    {"category": "E. Monitoring & Incident Response", "item": "Incident response contacts updated", "risk_level": "Medium"},
    {"category": "E. Monitoring & Incident Response", "item": "Tabletop exercise completed", "risk_level": "High"},
    {"category": "E. Monitoring & Incident Response", "item": "Phishing awareness training conducted", "risk_level": "Medium"},
]

OWNERS = ["J. Martinez", "A. Chen", "R. Williams", "S. Patel", "M. Johnson", "K. Davis"]
STATUSES = ["Compliant", "In Progress", "Not Started", "Needs Review", "Not Applicable"]


def generate_checklist_df() -> pd.DataFrame:
    """Generate demo checklist with varied statuses."""
    rows = []
    base_date = datetime.now()
    for i, item in enumerate(CHECKLIST_TEMPLATE):
        status = STATUSES[i % len(STATUSES)]
        if i in (5, 12, 17):
            status = "Not Started"
        elif i in (0, 2, 6):
            status = "Compliant"
        rows.append({
            "item_id": f"CHK-{i + 1:03d}",
            "category": item["category"],
            "item": item["item"],
            "status": status,
            "owner": OWNERS[i % len(OWNERS)],
            "due_date": (base_date + timedelta(days=30 + i * 3)).strftime("%Y-%m-%d"),
            "evidence_notes": "Demo evidence placeholder" if status == "Compliant" else "",
            "risk_level": item["risk_level"],
            "last_updated": (base_date - timedelta(days=i)).strftime("%Y-%m-%d"),
        })
    return pd.DataFrame(rows)


def generate_cyber_findings_df() -> pd.DataFrame:
    """Generate sample election cybersecurity findings."""
    findings = [
        ("MFA not enabled for privileged election admin account", "Identity & Access", "Election Admin Portal", 4, 5, "Open"),
        ("Outdated endpoint protection signatures", "Network Security", "EMS Workstations", 3, 4, "Open"),
        ("Unreviewed third-party vendor access", "Governance", "Vendor Gateway", 4, 4, "Under Review"),
        ("Missing incident response tabletop exercise", "Incident Response", "Organization-wide", 3, 5, "Open"),
        ("Election server backup test overdue", "Election Systems", "EMS Server Cluster", 4, 5, "Open"),
        ("Firewall rule review overdue", "Network Security", "Perimeter Firewall", 3, 4, "Open"),
        ("Weak password policy detected", "Identity & Access", "Active Directory", 3, 3, "Resolved"),
        ("Unencrypted removable media risk", "Election Systems", "Tabulation Laptops", 2, 4, "Open"),
    ]
    rows = []
    base = datetime.now()
    for i, (title, cat, system, likelihood, impact, status) in enumerate(findings):
        score = likelihood * impact
        if score <= 4:
            severity = "Low"
        elif score <= 9:
            severity = "Medium"
        elif score <= 15:
            severity = "High"
        else:
            severity = "Critical"
        rows.append({
            "finding_id": f"FND-{i + 1:04d}",
            "risk_title": title,
            "category": cat,
            "affected_system": system,
            "severity": severity,
            "likelihood": likelihood,
            "impact": impact,
            "risk_score": score,
            "owner": OWNERS[i % len(OWNERS)],
            "status": status,
            "detected_date": (base - timedelta(days=10 + i * 5)).strftime("%Y-%m-%d"),
            "recommended_action": f"Remediate: {title.split()[0].lower()} control gap per CISA guidance",
        })
    return pd.DataFrame(rows)


def generate_bank_transactions_df(n: int = 80) -> pd.DataFrame:
    """Generate sample bank transactions including round-tripping patterns."""
    rng = np.random.default_rng(42)
    accounts = [f"ACC-{1000 + i}" for i in range(12)]
    related_pairs = [("ACC-1001", "ACC-1002"), ("ACC-1003", "ACC-1004"), ("ACC-1005", "ACC-1006")]
    rows = []
    tx_id = 1
    base = datetime(2025, 1, 1)

    # Normal transactions
    for _ in range(n - 6):
        acc = rng.choice(accounts)
        counter = rng.choice([a for a in accounts if a != acc])
        amount = round(float(rng.uniform(500, 50000)), 2)
        dt = base + timedelta(days=int(rng.integers(0, 180)))
        rows.append({
            "transaction_id": f"TXN-{tx_id:05d}",
            "transaction_date": dt.strftime("%Y-%m-%d"),
            "account_id": acc,
            "counterparty_account_id": counter,
            "transaction_type": rng.choice(["Debit", "Credit"]),
            "amount": amount,
            "currency": "USD",
            "description": "Routine operational transfer",
            "related_account_flag": "N",
        })
        tx_id += 1

    # Round-tripping demo patterns
    for src, dst in related_pairs:
        amount = round(float(rng.uniform(25000, 75000)), 2)
        out_date = base + timedelta(days=45)
        ret_date = out_date + timedelta(days=int(rng.integers(3, 14)))
        rows.append({
            "transaction_id": f"TXN-{tx_id:05d}",
            "transaction_date": out_date.strftime("%Y-%m-%d"),
            "account_id": src,
            "counterparty_account_id": dst,
            "transaction_type": "Debit",
            "amount": amount,
            "currency": "USD",
            "description": "Inter-account transfer",
            "related_account_flag": "Y",
        })
        tx_id += 1
        rows.append({
            "transaction_id": f"TXN-{tx_id:05d}",
            "transaction_date": ret_date.strftime("%Y-%m-%d"),
            "account_id": dst,
            "counterparty_account_id": src,
            "transaction_type": "Credit",
            "amount": amount * 0.998,
            "currency": "USD",
            "description": "Return transfer",
            "related_account_flag": "Y",
        })
        tx_id += 1

    return pd.DataFrame(rows)


def generate_bank_charges_df() -> pd.DataFrame:
    """Generate bank charges and interest sample data with variances."""
    rows = [
        {"account_id": "ACC-1001", "bank_name": "First National", "transaction_date": "2025-03-15",
         "transaction_amount": 150000, "approved_interest_rate": 2.5, "actual_interest_rate": 2.5,
         "approved_bank_charge": 25.0, "actual_bank_charge": 25.0},
        {"account_id": "ACC-1002", "bank_name": "Metro Trust", "transaction_date": "2025-03-15",
         "transaction_amount": 320000, "approved_interest_rate": 3.0, "actual_interest_rate": 3.45,
         "approved_bank_charge": 35.0, "actual_bank_charge": 52.0},
        {"account_id": "ACC-1003", "bank_name": "Capital Bank", "transaction_date": "2025-03-15",
         "transaction_amount": 89000, "approved_interest_rate": 2.8, "actual_interest_rate": 2.8,
         "approved_bank_charge": 20.0, "actual_bank_charge": 45.0},
        {"account_id": "ACC-1004", "bank_name": "State Treasury Bank", "transaction_date": "2025-03-15",
         "transaction_amount": 500000, "approved_interest_rate": 2.2, "actual_interest_rate": 2.9,
         "approved_bank_charge": 50.0, "actual_bank_charge": 50.0},
        {"account_id": "ACC-1005", "bank_name": "Regional CU", "transaction_date": "2025-03-15",
         "transaction_amount": 75000, "approved_interest_rate": 0.0, "actual_interest_rate": 0.0,
         "approved_bank_charge": 15.0, "actual_bank_charge": 15.0},
    ]
    return pd.DataFrame(rows)


def generate_account_balances_df() -> pd.DataFrame:
    """Generate account balance data with idle balance candidates."""
    base = datetime.now()
    rows = [
        {"account_id": "ACC-1001", "bank_name": "First National", "balance_date": base.strftime("%Y-%m-%d"),
         "current_balance": 125000, "minimum_required_balance": 50000, "last_transaction_date": (base - timedelta(days=2)).strftime("%Y-%m-%d"),
         "operating_cash_limit": 100000},
        {"account_id": "ACC-1002", "bank_name": "Metro Trust", "balance_date": base.strftime("%Y-%m-%d"),
         "current_balance": 485000, "minimum_required_balance": 75000, "last_transaction_date": (base - timedelta(days=45)).strftime("%Y-%m-%d"),
         "operating_cash_limit": 150000},
        {"account_id": "ACC-1003", "bank_name": "Capital Bank", "balance_date": base.strftime("%Y-%m-%d"),
         "current_balance": 92000, "minimum_required_balance": 25000, "last_transaction_date": (base - timedelta(days=5)).strftime("%Y-%m-%d"),
         "operating_cash_limit": 80000},
        {"account_id": "ACC-1004", "bank_name": "State Treasury Bank", "balance_date": base.strftime("%Y-%m-%d"),
         "current_balance": 720000, "minimum_required_balance": 100000, "last_transaction_date": (base - timedelta(days=62)).strftime("%Y-%m-%d"),
         "operating_cash_limit": 200000},
        {"account_id": "ACC-1005", "bank_name": "Regional CU", "balance_date": base.strftime("%Y-%m-%d"),
         "current_balance": 45000, "minimum_required_balance": 10000, "last_transaction_date": (base - timedelta(days=1)).strftime("%Y-%m-%d"),
         "operating_cash_limit": 40000},
        {"account_id": "ACC-1006", "bank_name": "County Bank", "balance_date": base.strftime("%Y-%m-%d"),
         "current_balance": 310000, "minimum_required_balance": 50000, "last_transaction_date": (base - timedelta(days=38)).strftime("%Y-%m-%d"),
         "operating_cash_limit": 120000},
    ]
    return pd.DataFrame(rows)


def generate_signatories_df() -> pd.DataFrame:
    """Generate authorized signatory master data."""
    rows = [
        {"account_id": "ACC-1001", "signatory_id": "SIG-001", "signatory_name": "Jane Martinez", "status": "Active",
         "approval_limit": 100000, "effective_from": "2024-01-01", "effective_to": "2026-12-31"},
        {"account_id": "ACC-1001", "signatory_id": "SIG-002", "signatory_name": "Robert Chen", "status": "Active",
         "approval_limit": 250000, "effective_from": "2024-01-01", "effective_to": "2026-12-31"},
        {"account_id": "ACC-1002", "signatory_id": "SIG-003", "signatory_name": "Sarah Williams", "status": "Active",
         "approval_limit": 150000, "effective_from": "2024-01-01", "effective_to": "2026-12-31"},
        {"account_id": "ACC-1003", "signatory_id": "SIG-004", "signatory_name": "Michael Johnson", "status": "Inactive",
         "approval_limit": 50000, "effective_from": "2023-01-01", "effective_to": "2024-12-31"},
        {"account_id": "ACC-1004", "signatory_id": "SIG-005", "signatory_name": "Karen Davis", "status": "Active",
         "approval_limit": 500000, "effective_from": "2024-01-01", "effective_to": "2026-12-31"},
    ]
    return pd.DataFrame(rows)


def generate_approvals_df() -> pd.DataFrame:
    """Generate transaction approval records with intentional exceptions."""
    rows = [
        {"transaction_id": "TXN-00001", "account_id": "ACC-1001", "transaction_amount": 45000,
         "transaction_date": "2025-02-10", "approver_id": "SIG-001", "approver_name": "Jane Martinez", "approval_status": "Approved"},
        {"transaction_id": "TXN-00002", "account_id": "ACC-1001", "transaction_amount": 175000,
         "transaction_date": "2025-02-15", "approver_id": "SIG-001", "approver_name": "Jane Martinez", "approval_status": "Approved"},
        {"transaction_id": "TXN-00003", "account_id": "ACC-1002", "transaction_amount": 200000,
         "transaction_date": "2025-02-20", "approver_id": "SIG-003", "approver_name": "Sarah Williams", "approval_status": "Approved"},
        {"transaction_id": "TXN-00004", "account_id": "ACC-1003", "transaction_amount": 85000,
         "transaction_date": "2025-03-01", "approver_id": "SIG-004", "approver_name": "Michael Johnson", "approval_status": "Approved"},
        {"transaction_id": "TXN-00005", "account_id": "ACC-1004", "transaction_amount": 120000,
         "transaction_date": "2025-03-05", "approver_id": "SIG-999", "approver_name": "Unknown Approver", "approval_status": "Approved"},
        {"transaction_id": "TXN-00006", "account_id": "ACC-1001", "transaction_amount": 95000,
         "transaction_date": "2025-03-10", "approver_id": "SIG-002", "approver_name": "Robert Chen", "approval_status": "Approved"},
    ]
    return pd.DataFrame(rows)


def generate_monthly_trend() -> pd.DataFrame:
    """Generate monthly risk trend data for charts."""
    months = pd.date_range(end=datetime.now(), periods=6, freq="MS")
    rng = np.random.default_rng(7)
    return pd.DataFrame({
        "month": [m.strftime("%Y-%m") for m in months],
        "cyber_risks": rng.integers(3, 12, size=6),
        "treasury_alerts": rng.integers(2, 10, size=6),
        "resolved": rng.integers(1, 8, size=6),
    })


def generate_department_compliance() -> pd.DataFrame:
    """Generate department/system compliance summary."""
    return pd.DataFrame([
        {"department": "Election Operations", "system": "EMS Portal", "compliance_pct": 78, "open_findings": 4, "status": "Needs Review"},
        {"department": "IT Security", "system": "Identity Platform", "compliance_pct": 92, "open_findings": 1, "status": "Compliant"},
        {"department": "Treasury", "system": "Banking Portal", "compliance_pct": 85, "open_findings": 3, "status": "In Progress"},
        {"department": "Vendor Management", "system": "Vendor Gateway", "compliance_pct": 65, "open_findings": 5, "status": "At Risk"},
        {"department": "Network Ops", "system": "Firewall Cluster", "compliance_pct": 88, "open_findings": 2, "status": "Compliant"},
    ])


def default_settings() -> dict[str, Any]:
    """Return default application settings."""
    return {
        "cyber": {
            "critical_threshold": 16,
            "checklist_target_pct": 90,
            "critical_alert_threshold": 3,
            "default_incident_owner": "J. Martinez",
        },
        "treasury": {
            "round_trip_days": 30,
            "amount_tolerance_pct": 2.0,
            "idle_balance_threshold": 50000,
            "idle_days_threshold": 30,
            "bank_charge_variance_pct": 10.0,
            "interest_variance_pct": 0.25,
            "approval_limit_tolerance": 0.0,
        },
    }
