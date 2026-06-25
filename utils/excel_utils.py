"""Excel import/export utilities and sample template generation."""

from __future__ import annotations

import io
from typing import Any

import pandas as pd


# Required columns per dataset type
TEMPLATE_SCHEMAS: dict[str, list[str]] = {
    "Bank Transactions": [
        "transaction_id", "transaction_date", "account_id", "counterparty_account_id",
        "transaction_type", "amount", "currency", "description", "related_account_flag",
    ],
    "Bank Charges and Interest": [
        "account_id", "bank_name", "transaction_date", "transaction_amount",
        "approved_interest_rate", "actual_interest_rate", "approved_bank_charge", "actual_bank_charge",
    ],
    "Account Balances": [
        "account_id", "bank_name", "balance_date", "current_balance",
        "minimum_required_balance", "last_transaction_date", "operating_cash_limit",
    ],
    "Authorized Signatories": [
        "account_id", "signatory_id", "signatory_name", "status",
        "approval_limit", "effective_from", "effective_to",
    ],
    "Transaction Approvals": [
        "transaction_id", "account_id", "transaction_amount", "transaction_date",
        "approver_id", "approver_name", "approval_status",
    ],
    "Election Cybersecurity Checklist": [
        "item_id", "category", "item", "status", "owner", "due_date",
        "evidence_notes", "risk_level", "last_updated",
    ],
    "Cybersecurity Findings": [
        "finding_id", "risk_title", "category", "affected_system", "severity",
        "likelihood", "impact", "risk_score", "owner", "status",
        "detected_date", "recommended_action",
    ],
}

# Map session state keys
DATASET_KEYS: dict[str, str] = {
    "Bank Transactions": "bank_transactions",
    "Bank Charges and Interest": "bank_charges",
    "Account Balances": "account_balances",
    "Authorized Signatories": "signatories",
    "Transaction Approvals": "approvals",
    "Election Cybersecurity Checklist": "checklist",
    "Cybersecurity Findings": "findings",
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names to lowercase with underscores."""
    df = df.copy()
    df.columns = [
        str(c).strip().lower().replace(" ", "_").replace("-", "_")
        for c in df.columns
    ]
    return df


def validate_columns(df: pd.DataFrame, dataset_type: str) -> dict[str, Any]:
    """Validate uploaded DataFrame against required schema."""
    required = TEMPLATE_SCHEMAS.get(dataset_type, [])
    df = normalize_columns(df)
    present = set(df.columns)
    required_set = set(required)
    missing = list(required_set - present)
    extra = list(present - required_set)
    return {
        "valid": len(missing) == 0,
        "missing": missing,
        "extra": extra,
        "detected": list(df.columns),
        "required": required,
    }


def apply_column_mapping(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    """Rename uploaded columns to system column names."""
    df = normalize_columns(df)
    rename_map = {k: v for k, v in mapping.items() if k and v and k in df.columns}
    return df.rename(columns=rename_map)


def read_uploaded_file(uploaded_file) -> pd.DataFrame | None:
    """Read uploaded Excel or CSV file into DataFrame."""
    if uploaded_file is None:
        return None
    try:
        name = uploaded_file.name.lower()
        if name.endswith(".csv"):
            return pd.read_csv(uploaded_file)
        return pd.read_excel(uploaded_file)
    except Exception as e:
        raise ValueError(f"Unable to read file: {e}") from e


def export_to_excel(dfs: dict[str, pd.DataFrame], sheet_prefix: str = "Report") -> bytes:
    """Export multiple DataFrames to Excel bytes."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        for i, (name, df) in enumerate(dfs.items()):
            safe_name = name[:31] if len(name) <= 31 else name[:28] + "..."
            if df is not None and not df.empty:
                df.to_excel(writer, sheet_name=safe_name, index=False)
            else:
                pd.DataFrame({"message": ["No data available"]}).to_excel(
                    writer, sheet_name=safe_name, index=False
                )
    buffer.seek(0)
    return buffer.getvalue()


def export_to_csv(df: pd.DataFrame) -> bytes:
    """Export DataFrame to CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def create_sample_templates() -> bytes:
    """Create multi-sheet Excel workbook with empty template structures."""
    from utils.data_generator import (
        generate_account_balances_df,
        generate_approvals_df,
        generate_bank_charges_df,
        generate_bank_transactions_df,
        generate_checklist_df,
        generate_cyber_findings_df,
        generate_signatories_df,
    )

    samples = {
        "Bank Transactions": generate_bank_transactions_df(20),
        "Bank Charges and Interest": generate_bank_charges_df(),
        "Account Balances": generate_account_balances_df(),
        "Authorized Signatories": generate_signatories_df(),
        "Transaction Approvals": generate_approvals_df(),
        "Election Cybersecurity Checklist": generate_checklist_df(),
        "Cybersecurity Findings": generate_cyber_findings_df(),
    }
    return export_to_excel(samples)


def generate_html_report(title: str, summary: str, kpis: dict, tables: dict[str, pd.DataFrame]) -> str:
    """Generate PDF-ready HTML report layout."""
    kpi_html = "".join(
        f'<div class="kpi"><div class="kpi-label">{k}</div><div class="kpi-val">{v}</div></div>'
        for k, v in kpis.items()
    )
    table_html = ""
    for name, df in tables.items():
        if df is not None and not df.empty:
            table_html += f"<h3>{name}</h3>{df.to_html(index=False, classes='data-table')}"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
body {{ font-family: Inter, Arial, sans-serif; background: #0a1628; color: #e2e8f0; padding: 2rem; }}
.header {{ border-bottom: 2px solid #00d4ff; padding-bottom: 1rem; margin-bottom: 2rem; }}
.header h1 {{ color: #00d4ff; margin: 0; }}
.kpi-grid {{ display: flex; gap: 1rem; flex-wrap: wrap; margin: 1.5rem 0; }}
.kpi {{ background: #0d2137; border: 1px solid #00d4ff33; border-radius: 8px; padding: 1rem; min-width: 140px; }}
.kpi-label {{ color: #94a3b8; font-size: 0.8rem; }}
.kpi-val {{ color: #00d4ff; font-size: 1.5rem; font-weight: bold; }}
.data-table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; }}
.data-table th, .data-table td {{ border: 1px solid #334155; padding: 8px; text-align: left; }}
.data-table th {{ background: #0d2137; color: #00d4ff; }}
.summary {{ background: #0d2137; padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; }}
</style>
</head>
<body>
<div class="header">
<h1>{title}</h1>
<p>Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}</p>
</div>
<div class="summary"><p>{summary}</p></div>
<div class="kpi-grid">{kpi_html}</div>
{table_html}
</body>
</html>"""
