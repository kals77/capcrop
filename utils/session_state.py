"""Session state initialization and persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from utils.data_generator import (
    default_settings,
    generate_account_balances_df,
    generate_approvals_df,
    generate_bank_charges_df,
    generate_bank_transactions_df,
    generate_checklist_df,
    generate_cyber_findings_df,
    generate_department_compliance,
    generate_monthly_trend,
    generate_signatories_df,
)


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CHECKLIST_FILE = DATA_DIR / "checklist.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
ALERTS_FILE = DATA_DIR / "alerts.json"


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _df_to_records(df: pd.DataFrame) -> list:
    return df.to_dict(orient="records") if df is not None and not df.empty else []


def _records_to_df(records: list) -> pd.DataFrame:
    return pd.DataFrame(records) if records else pd.DataFrame()


def load_checklist_from_disk() -> pd.DataFrame | None:
    """Load persisted checklist if available."""
    if CHECKLIST_FILE.exists():
        try:
            with open(CHECKLIST_FILE, "r", encoding="utf-8") as f:
                return pd.DataFrame(json.load(f))
        except (json.JSONDecodeError, OSError):
            return None
    return None


def save_checklist_to_disk(df: pd.DataFrame) -> None:
    """Persist checklist to JSON."""
    _ensure_data_dir()
    with open(CHECKLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(_df_to_records(df), f, indent=2, default=str)


def load_settings_from_disk() -> dict | None:
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None
    return None


def save_settings_to_disk(settings: dict) -> None:
    _ensure_data_dir()
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def init_session_state() -> None:
    """Initialize all session state keys with demo data."""
    if "initialized" in st.session_state:
        return

    _ensure_data_dir()

    st.session_state.settings = load_settings_from_disk() or default_settings()
    st.session_state.checklist = load_checklist_from_disk() or generate_checklist_df()
    st.session_state.findings = generate_cyber_findings_df()
    st.session_state.bank_transactions = generate_bank_transactions_df()
    st.session_state.bank_charges = generate_bank_charges_df()
    st.session_state.account_balances = generate_account_balances_df()
    st.session_state.signatories = generate_signatories_df()
    st.session_state.approvals = generate_approvals_df()
    st.session_state.monthly_trend = generate_monthly_trend()
    st.session_state.dept_compliance = generate_department_compliance()
    st.session_state.alerts_custom = _records_to_df([])

    st.session_state.initialized = True


def reset_demo_data() -> None:
    """Reset all data to demo defaults."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]

    if CHECKLIST_FILE.exists():
        CHECKLIST_FILE.unlink()
    if SETTINGS_FILE.exists():
        SETTINGS_FILE.unlink()
    if ALERTS_FILE.exists():
        ALERTS_FILE.unlink()

    init_session_state()


def get_session_dict() -> dict[str, Any]:
    """Return session data as dict for report/detection modules."""
    return {
        "settings": st.session_state.get("settings", default_settings()),
        "checklist": st.session_state.get("checklist"),
        "findings": st.session_state.get("findings"),
        "bank_transactions": st.session_state.get("bank_transactions"),
        "bank_charges": st.session_state.get("bank_charges"),
        "account_balances": st.session_state.get("account_balances"),
        "signatories": st.session_state.get("signatories"),
        "approvals": st.session_state.get("approvals"),
        "dept_compliance": st.session_state.get("dept_compliance"),
        "monthly_trend": st.session_state.get("monthly_trend"),
    }
