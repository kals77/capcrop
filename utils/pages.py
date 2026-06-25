"""Page renderers for CAP AI Monitor."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st

from utils.detection_engine import (
    calculate_checklist_completion,
    calculate_security_posture,
    calculate_bank_charge_variance,
    detect_idle_balances,
    detect_round_tripping,
    generate_alerts,
    verify_authorized_signatories,
)
from utils.excel_utils import (
    DATASET_KEYS,
    TEMPLATE_SCHEMAS,
    apply_column_mapping,
    export_to_excel,
    read_uploaded_file,
    validate_columns,
)
from utils.report_generator import REPORT_DEFINITIONS, build_report, report_download_csv
from utils.session_state import get_session_dict, reset_demo_data, save_checklist_to_disk, save_settings_to_disk
from utils.styling import render_kpi_card, severity_color


def _treasury_data():
    """Run treasury detections with current settings."""
    s = get_session_dict()
    t = s["settings"]["treasury"]
    return {
        "round_tripping": detect_round_tripping(
            s["bank_transactions"],
            days_window=int(t["round_trip_days"]),
            tolerance_pct=float(t["amount_tolerance_pct"]),
        ),
        "variance": calculate_bank_charge_variance(
            s["bank_charges"],
            charge_threshold_pct=float(t["bank_charge_variance_pct"]),
            interest_threshold_pct=float(t["interest_variance_pct"]),
        ),
        "idle": detect_idle_balances(
            s["account_balances"],
            idle_days_threshold=int(t["idle_days_threshold"]),
            idle_balance_threshold=float(t["idle_balance_threshold"]),
        ),
        "signatory": verify_authorized_signatories(
            s["approvals"],
            s["signatories"],
            tolerance=float(t["approval_limit_tolerance"]),
        ),
    }


def render_dashboard(logo_b64):
    """Executive Dashboard page."""
    s = get_session_dict()
    treasury = _treasury_data()
    posture = calculate_security_posture(s["checklist"], s["findings"], s["settings"])
    completion = calculate_checklist_completion(s["checklist"])
    alerts = generate_alerts(
        s["findings"], treasury["round_tripping"], treasury["variance"],
        treasury["idle"], treasury["signatory"], s["settings"],
    )

    open_critical = len(s["findings"][
        (s["findings"]["severity"] == "Critical") & (s["findings"]["status"].isin(["Open", "Under Review"]))
    ]) if not s["findings"].empty else 0
    high_risk_txn = len(treasury["round_tripping"][treasury["round_tripping"]["risk_score"] >= 50]) if not treasury["round_tripping"].empty else 0
    pending_recon = len(treasury["variance"][treasury["variance"]["status"] == "Flagged"]) if not treasury["variance"].empty else 0

    kpis = [
        ("Overall Security Posture Score", f"{posture['score']}", "kpi-blue"),
        ("CISA Checklist Completion %", f"{completion['overall_pct']}%", "kpi-green" if completion["overall_pct"] >= 80 else "kpi-yellow"),
        ("Open Critical Findings", str(open_critical), "kpi-red" if open_critical else "kpi-green"),
        ("High-Risk Financial Transactions", str(high_risk_txn), "kpi-red" if high_risk_txn else "kpi-green"),
        ("Pending Bank Reconciliation Items", str(pending_recon), "kpi-yellow" if pending_recon else "kpi-green"),
        ("Unauthorized Approver Alerts", str(len(treasury["signatory"])), "kpi-red" if len(treasury["signatory"]) else "kpi-green"),
        ("Idle Balance Alerts", str(len(treasury["idle"])), "kpi-yellow" if len(treasury["idle"]) else "kpi-green"),
        ("Round-Tripping Alerts", str(len(treasury["round_tripping"])), "kpi-red" if len(treasury["round_tripping"]) else "kpi-green"),
    ]

    cols = st.columns(4)
    for i, (label, val, color) in enumerate(kpis):
        with cols[i % 4]:
            st.markdown(render_kpi_card(label, val, color), unsafe_allow_html=True)

    st.markdown("---")
    c1, c2, c3 = st.columns(3)

    with c1:
        st.subheader("Security Posture Gauge")
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=posture["score"],
            domain={"x": [0, 1], "y": [0, 1]},
            title={"text": "Posture Score", "font": {"color": "#94a3b8"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#94a3b8"},
                "bar": {"color": "#00d4ff"},
                "bgcolor": "#0d2137",
                "bordercolor": "#00d4ff",
                "steps": [
                    {"range": [0, 50], "color": "rgba(239,68,68,0.3)"},
                    {"range": [50, 75], "color": "rgba(234,179,8,0.3)"},
                    {"range": [75, 100], "color": "rgba(34,197,94,0.3)"},
                ],
            },
            number={"font": {"color": "#00d4ff"}},
        ))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=280)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Checklist Completion")
        done = completion["compliant_count"]
        remaining = completion["total"] - done
        fig = px.pie(
            values=[done, remaining], names=["Compliant", "Remaining"],
            hole=0.55, color_discrete_sequence=["#22c55e", "#334155"],
        )
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=280, showlegend=True)
        st.plotly_chart(fig, use_container_width=True)

    with c3:
        st.subheader("Risk Findings by Severity")
        if not s["findings"].empty:
            sev_counts = s["findings"]["severity"].value_counts().reset_index()
            sev_counts.columns = ["severity", "count"]
            color_map = {"Low": "#22c55e", "Medium": "#eab308", "High": "#f97316", "Critical": "#ef4444"}
            fig = px.bar(sev_counts, x="severity", y="count", color="severity", color_discrete_map=color_map)
        else:
            fig = go.Figure()
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=280, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    c4, c5 = st.columns(2)
    with c4:
        st.subheader("Treasury Alerts by Category")
        if not alerts.empty:
            cat_counts = alerts["alert_type"].value_counts().reset_index()
            cat_counts.columns = ["category", "count"]
            fig = px.pie(cat_counts, values="count", names="category", hole=0.4, color_discrete_sequence=px.colors.sequential.Teal)
        else:
            fig = go.Figure()
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=300)
        st.plotly_chart(fig, use_container_width=True)

    with c5:
        st.subheader("Monthly Risk Trend")
        trend = s["monthly_trend"]
        fig = px.line(trend, x="month", y=["cyber_risks", "treasury_alerts", "resolved"],
                      labels={"value": "Count", "variable": "Metric"},
                      color_discrete_map={"cyber_risks": "#ef4444", "treasury_alerts": "#eab308", "resolved": "#22c55e"})
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=300)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Department / System Compliance")
    st.dataframe(s["dept_compliance"], use_container_width=True, hide_index=True)

    st.subheader("Top Priority Actions")
    priorities = [
        ("critical", "Enable MFA for privileged accounts"),
        ("critical", "Review election system vendor access"),
        ("warning", "Investigate suspicious circular fund movement"),
        ("warning", "Approve pending bank reconciliation items"),
        ("", "Validate transaction approver permissions"),
    ]
    for cls, text in priorities:
        css = f"priority-card {cls}".strip()
        st.markdown(f'<div class="{css}">🔒 {text}</div>', unsafe_allow_html=True)


def render_checklist():
    """Election Cybersecurity Checklist page."""
    df = st.session_state.checklist.copy()
    completion = calculate_checklist_completion(df)

    st.metric("Overall Completion Score", f"{completion['overall_pct']}%")
    st.progress(completion["overall_pct"] / 100)

    for cat, pct in completion["by_category"].items():
        short = cat.split(". ")[-1] if ". " in cat else cat
        st.markdown(f"**{short}** — {pct}%")
        st.progress(pct / 100)

    st.markdown("---")
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        cat_filter = st.multiselect("Category", df["category"].unique(), default=list(df["category"].unique()))
    with fc2:
        status_filter = st.multiselect("Status", df["status"].unique(), default=list(df["status"].unique()))
    with fc3:
        owner_filter = st.multiselect("Owner", df["owner"].unique(), default=list(df["owner"].unique()))
    with fc4:
        risk_filter = st.multiselect("Risk Level", df["risk_level"].unique(), default=list(df["risk_level"].unique()))

    search = st.text_input("Search items", placeholder="Search checklist...")
    filtered = df[
        df["category"].isin(cat_filter) & df["status"].isin(status_filter)
        & df["owner"].isin(owner_filter) & df["risk_level"].isin(risk_filter)
    ]
    if search:
        filtered = filtered[filtered["item"].str.contains(search, case=False, na=False)]

    st.dataframe(filtered, use_container_width=True, hide_index=True)

    st.subheader("Update Checklist Item")
    item_ids = df["item_id"].tolist()
    selected = st.selectbox("Select Item", item_ids)
    idx = df[df["item_id"] == selected].index[0]

    uc1, uc2, uc3 = st.columns(3)
    with uc1:
        new_status = st.selectbox("Status", ["Compliant", "In Progress", "Not Started", "Not Applicable", "Needs Review"],
                                  index=["Compliant", "In Progress", "Not Started", "Not Applicable", "Needs Review"].index(df.at[idx, "status"]))
    with uc2:
        new_owner = st.text_input("Owner", df.at[idx, "owner"])
    with uc3:
        new_due = st.text_input("Due Date", df.at[idx, "due_date"])
    notes = st.text_area("Evidence / Notes", df.at[idx, "evidence_notes"])

    if st.button("Save Changes", type="primary"):
        st.session_state.checklist.at[idx, "status"] = new_status
        st.session_state.checklist.at[idx, "owner"] = new_owner
        st.session_state.checklist.at[idx, "due_date"] = new_due
        st.session_state.checklist.at[idx, "evidence_notes"] = notes
        st.session_state.checklist.at[idx, "last_updated"] = pd.Timestamp.now().strftime("%Y-%m-%d")
        save_checklist_to_disk(st.session_state.checklist)
        st.success("Checklist updated and saved.")
        st.rerun()

    if st.button("Export Checklist to Excel"):
        data = export_to_excel({"Checklist": st.session_state.checklist})
        st.download_button("Download Excel", data, "cisa_checklist.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def render_risk_monitor():
    """Cybersecurity Risk Monitor page."""
    df = st.session_state.findings.copy()

    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        sev_f = st.multiselect("Severity", df["severity"].unique(), default=list(df["severity"].unique()), key="risk_sev")
    with fc2:
        stat_f = st.multiselect("Status", df["status"].unique(), default=list(df["status"].unique()), key="risk_stat")
    with fc3:
        cat_f = st.multiselect("Category", df["category"].unique(), default=list(df["category"].unique()), key="risk_cat")

    filtered = df[df["severity"].isin(sev_f) & df["status"].isin(stat_f) & df["category"].isin(cat_f)]

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Risk Heatmap (Likelihood × Impact)")
        heat = filtered.groupby(["likelihood", "impact"]).size().reset_index(name="count")
        if not heat.empty:
            pivot = heat.pivot(index="likelihood", columns="impact", values="count").fillna(0)
            fig = px.imshow(pivot, color_continuous_scale="RdYlGn_r", aspect="auto")
        else:
            fig = go.Figure()
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=300)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Severity Distribution")
        if not filtered.empty:
            fig = px.bar(filtered["severity"].value_counts().reset_index(), x="count", y="severity", orientation="h",
                         color="severity", color_discrete_map={"Low": "#22c55e", "Medium": "#eab308", "High": "#f97316", "Critical": "#ef4444"})
        else:
            fig = go.Figure()
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font={"color": "#e2e8f0"}, height=300, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(filtered, use_container_width=True, hide_index=True)

    resolve_id = st.selectbox("Mark Finding as Resolved", ["—"] + filtered["finding_id"].tolist())
    if st.button("Mark as Resolved") and resolve_id != "—":
        idx = st.session_state.findings[st.session_state.findings["finding_id"] == resolve_id].index[0]
        st.session_state.findings.at[idx, "status"] = "Resolved"
        st.success(f"{resolve_id} marked as Resolved.")
        st.rerun()

    st.subheader("Recommended Remediation")
    open_findings = filtered[filtered["status"].isin(["Open", "Under Review"])]
    for _, row in open_findings.head(5).iterrows():
        st.markdown(f'<div class="priority-card warning"><strong>{row["risk_title"]}</strong><br>{row["recommended_action"]}</div>', unsafe_allow_html=True)

    if st.button("Export Findings Report"):
        data = export_to_excel({"Findings": st.session_state.findings})
        st.download_button("Download", data, "cyber_findings.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def render_treasury():
    """Treasury & Banking Monitor page."""
    treasury = _treasury_data()
    tabs = st.tabs(["Round-Tripping", "Bank Charges / Interest", "Idle Balances", "Authorized Signatories"])

    with tabs[0]:
        st.subheader("Round-Tripping Detection")
        st.caption("Identifies suspicious fund movements returning to related accounts within the configured window.")
        if not treasury["round_tripping"].empty:
            st.dataframe(treasury["round_tripping"], use_container_width=True, hide_index=True)
        else:
            st.info("No round-tripping alerts detected with current data and settings.")

    with tabs[1]:
        st.subheader("Bank Charges & Interest Variance")
        if not treasury["variance"].empty:
            flagged = treasury["variance"][treasury["variance"]["status"] == "Flagged"]
            st.dataframe(treasury["variance"], use_container_width=True, hide_index=True)
            if not flagged.empty:
                st.warning(f"{len(flagged)} account(s) flagged for variance.")
        else:
            st.info("No bank charge data available.")

    with tabs[2]:
        st.subheader("Idle Balance Monitoring")
        if not treasury["idle"].empty:
            st.dataframe(treasury["idle"], use_container_width=True, hide_index=True)
        else:
            st.success("No idle balance exceptions detected.")

    with tabs[3]:
        st.subheader("Authorized Signatory Verification")
        if not treasury["signatory"].empty:
            st.dataframe(treasury["signatory"], use_container_width=True, hide_index=True)
        else:
            st.success("No unauthorized approver exceptions detected.")


def render_excel_import():
    """Excel Import Center page."""
    dataset_type = st.selectbox("Dataset Type", list(TEMPLATE_SCHEMAS.keys()))

    if st.button("Download Sample Template"):
        from utils.excel_utils import create_sample_templates
        tpl = create_sample_templates()
        st.download_button("Download All Templates", tpl, "sample_templates.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.markdown(f"**Required columns:** `{', '.join(TEMPLATE_SCHEMAS[dataset_type])}`")

    uploaded = st.file_uploader("Upload Excel / CSV", type=["xlsx", "xls", "csv"], key=f"upload_{dataset_type}")

    if uploaded:
        try:
            raw_df = read_uploaded_file(uploaded)
            st.subheader("Preview (first 10 rows)")
            st.dataframe(raw_df.head(10), use_container_width=True)

            validation = validate_columns(raw_df, dataset_type)
            st.subheader("Column Validation")
            st.write("Detected columns:", validation["detected"])

            if validation["missing"]:
                st.warning(f"Missing columns: {', '.join(validation['missing'])}")
                st.subheader("Column Mapping")
                mapping = {}
                norm_df = raw_df.copy()
                norm_df.columns = [str(c).strip().lower().replace(" ", "_") for c in norm_df.columns]
                for req in validation["missing"]:
                    options = ["—"] + list(norm_df.columns)
                    choice = st.selectbox(f"Map '{req}' to", options, key=f"map_{dataset_type}_{req}")
                    if choice != "—":
                        mapping[choice] = req
                if st.button("Apply Mapping & Import"):
                    mapped = apply_column_mapping(raw_df, mapping)
                    v2 = validate_columns(mapped, dataset_type)
                    if v2["valid"]:
                        key = DATASET_KEYS[dataset_type]
                        st.session_state[key] = mapped
                        st.success(f"Successfully imported {len(mapped)} rows into {dataset_type}.")
                    else:
                        st.error(f"Still missing: {', '.join(v2['missing'])}")
            else:
                st.success("All required columns present.")
                if st.button("Import Data", type="primary"):
                    from utils.excel_utils import normalize_columns
                    key = DATASET_KEYS[dataset_type]
                    st.session_state[key] = normalize_columns(raw_df)
                    st.success(f"Successfully imported {len(st.session_state[key])} rows.")
        except ValueError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Import error: {e}. Please check file format and try again.")


def render_alerts():
    """Alerts & Findings unified center."""
    s = get_session_dict()
    treasury = _treasury_data()
    alerts = generate_alerts(
        s["findings"], treasury["round_tripping"], treasury["variance"],
        treasury["idle"], treasury["signatory"], s["settings"],
    )

    if alerts.empty:
        st.info("No alerts at this time.")
        return

    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        sev = st.multiselect("Severity", alerts["severity"].unique(), default=list(alerts["severity"].unique()), key="alert_sev")
    with fc2:
        stat = st.multiselect("Status", alerts["status"].unique(), default=list(alerts["status"].unique()), key="alert_stat")
    with fc3:
        cat = st.multiselect("Category", alerts["category"].unique(), default=list(alerts["category"].unique()), key="alert_cat")

    search = st.text_input("Search alerts")
    filtered = alerts[alerts["severity"].isin(sev) & alerts["status"].isin(stat) & alerts["category"].isin(cat)]
    if search:
        mask = filtered["description"].str.contains(search, case=False, na=False) | filtered["alert_id"].str.contains(search, case=False, na=False)
        filtered = filtered[mask]

    st.dataframe(filtered, use_container_width=True, hide_index=True)

    st.subheader("Manage Alert")
    alert_id = st.selectbox("Alert ID", filtered["alert_id"].tolist() if not filtered.empty else ["—"])
    if alert_id != "—":
        mc1, mc2, mc3 = st.columns(3)
        with mc1:
            new_owner = st.text_input("Assign Owner", s["settings"]["cyber"]["default_incident_owner"])
        with mc2:
            new_status = st.selectbox("Change Status", ["Open", "Under Review", "Escalated", "Resolved", "Closed"])
        with mc3:
            notes = st.text_input("Review Notes")
        if st.button("Update Alert"):
            st.success(f"Alert {alert_id} updated (demo — stored in session for this session).")

    if st.button("Export Alerts to Excel"):
        data = export_to_excel({"Alerts": alerts})
        st.download_button("Download", data, "alerts.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def render_reports():
    """Reports page with downloadable outputs."""
    report_name = st.selectbox("Select Report", REPORT_DEFINITIONS)
    session = get_session_dict()
    report = build_report(report_name, session)

    st.markdown(f"### {report['title']}")
    st.write(report["summary"])

    rc1, rc2, rc3 = st.columns(len(report["kpis"]))
    for i, (k, v) in enumerate(report["kpis"].items()):
        with [rc1, rc2, rc3][i % 3]:
            st.metric(k, v)

    st.subheader("Key Recommendations")
    for rec in report["recommendations"]:
        st.markdown(f"- {rec}")

    for tname, tdf in report["tables"].items():
        if tdf is not None and not tdf.empty:
            st.subheader(tname)
            st.dataframe(tdf, use_container_width=True, hide_index=True)

    dl1, dl2, dl3 = st.columns(3)
    with dl1:
        st.download_button("Download Excel", report["excel"], f"{report_name[:20]}.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    with dl2:
        csv_data = report_download_csv(report_name, session)
        st.download_button("Download CSV", csv_data, f"{report_name[:20]}.csv", "text/csv")
    with dl3:
        st.download_button("Download HTML Report", report["html"].encode("utf-8"), f"{report_name[:20]}.html", "text/html")


def render_settings():
    """Settings page."""
    settings = st.session_state.settings

    st.subheader("Cybersecurity Settings")
    cc1, cc2 = st.columns(2)
    with cc1:
        settings["cyber"]["critical_threshold"] = st.number_input("Critical risk score threshold", 1, 25, int(settings["cyber"]["critical_threshold"]))
        settings["cyber"]["checklist_target_pct"] = st.number_input("Checklist target completion %", 0, 100, int(settings["cyber"]["checklist_target_pct"]))
    with cc2:
        settings["cyber"]["critical_alert_threshold"] = st.number_input("Critical alert notification threshold", 1, 20, int(settings["cyber"]["critical_alert_threshold"]))
        settings["cyber"]["default_incident_owner"] = st.text_input("Default incident owner", settings["cyber"]["default_incident_owner"])

    st.subheader("Treasury Settings")
    tc1, tc2 = st.columns(2)
    with tc1:
        settings["treasury"]["round_trip_days"] = st.number_input("Round-tripping time window (days)", 1, 90, int(settings["treasury"]["round_trip_days"]))
        settings["treasury"]["amount_tolerance_pct"] = st.number_input("Amount matching tolerance %", 0.0, 10.0, float(settings["treasury"]["amount_tolerance_pct"]))
        settings["treasury"]["idle_balance_threshold"] = st.number_input("Idle balance threshold ($)", 0, 1000000, int(settings["treasury"]["idle_balance_threshold"]))
    with tc2:
        settings["treasury"]["idle_days_threshold"] = st.number_input("Idle days threshold", 1, 365, int(settings["treasury"]["idle_days_threshold"]))
        settings["treasury"]["bank_charge_variance_pct"] = st.number_input("Bank charge variance threshold %", 0.0, 50.0, float(settings["treasury"]["bank_charge_variance_pct"]))
        settings["treasury"]["interest_variance_pct"] = st.number_input("Interest variance threshold %", 0.0, 5.0, float(settings["treasury"]["interest_variance_pct"]))
        settings["treasury"]["approval_limit_tolerance"] = st.number_input("Approval limit tolerance ($)", 0.0, 10000.0, float(settings["treasury"]["approval_limit_tolerance"]))

    if st.button("Save Settings", type="primary"):
        st.session_state.settings = settings
        save_settings_to_disk(settings)
        st.success("Settings saved.")

    st.markdown("---")
    if st.button("Reset Demo Data", type="secondary"):
        reset_demo_data()
        st.success("Demo data reset.")
        st.rerun()
