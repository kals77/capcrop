# CAP AI — Election Cybersecurity & Treasury Control Monitor

A production-quality Streamlit dashboard for **election cybersecurity posture monitoring** (CISA-aligned) and **treasury/banking audit controls**. Built for audit presentations, university projects, and cybersecurity portfolio demonstrations.

![CAP AI](assets/cap-ai-logo(1).png)

## Features

- **Executive Dashboard** — KPIs, posture gauge, checklist donut, risk charts, priority actions
- **CISA Checklist Tracker** — 25 election security controls with status, owners, evidence, export
- **Cybersecurity Risk Monitor** — Findings table, heatmap, severity charts, remediation cards
- **Treasury & Banking Monitor** — Round-tripping, bank charge variance, idle balances, signatory verification
- **Excel Import Center** — Upload `.xlsx`, `.xls`, `.csv` with validation and column mapping
- **Alerts & Findings** — Unified alert center with filters and export
- **Reports** — 7 audit-ready reports (Excel, CSV, HTML)
- **Settings** — Configurable thresholds with demo data reset

## Installation

### 1. Clone or download the project

```bash
cd cap_ai_monitor
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

## Project Structure

```
cap_ai_monitor/
├── app.py                  # Main Streamlit entry point
├── requirements.txt        # Python dependencies
├── README.md
├── assets/
│   └── cap-ai-logo(1).png  # Application logo
├── data/                   # Runtime persistence (checklist, settings)
├── sample_data/
│   └── sample_templates.xlsx
└── utils/
    ├── data_generator.py   # Demo data and checklist templates
    ├── detection_engine.py # Treasury & risk detection logic
    ├── excel_utils.py      # Import/export and templates
    ├── report_generator.py # Report building
    ├── session_state.py    # Session init and persistence
    ├── styling.py          # Custom CSS theme
    └── pages.py            # Page renderers
```

## Expected Excel File Formats

### Bank Transactions

| Column | Description |
|--------|-------------|
| transaction_id | Unique transaction identifier |
| transaction_date | Date (YYYY-MM-DD) |
| account_id | Source account |
| counterparty_account_id | Destination/counterparty account |
| transaction_type | Debit / Credit |
| amount | Transaction amount |
| currency | e.g. USD |
| description | Transaction description |
| related_account_flag | Y / N |

### Bank Charges & Interest

| Column | Description |
|--------|-------------|
| account_id | Account identifier |
| bank_name | Bank name |
| transaction_date | Date |
| transaction_amount | Balance or transaction amount |
| approved_interest_rate | Sanctioned rate (%) |
| actual_interest_rate | Applied rate (%) |
| approved_bank_charge | Sanctioned fee |
| actual_bank_charge | Applied fee |

### Account Balances

| Column | Description |
|--------|-------------|
| account_id | Account identifier |
| bank_name | Bank name |
| balance_date | Snapshot date |
| current_balance | Current balance |
| minimum_required_balance | Minimum required |
| last_transaction_date | Last activity date |
| operating_cash_limit | Approved operating limit |

### Authorized Signatories

| Column | Description |
|--------|-------------|
| account_id | Account identifier |
| signatory_id | Signatory ID |
| signatory_name | Full name |
| status | Active / Inactive |
| approval_limit | Maximum approval amount |
| effective_from | Start date |
| effective_to | End date |

### Transaction Approvals

| Column | Description |
|--------|-------------|
| transaction_id | Transaction ID |
| account_id | Account ID |
| transaction_amount | Amount |
| transaction_date | Date |
| approver_id | Approver signatory ID |
| approver_name | Approver name |
| approval_status | Approved / Pending / Rejected |

Download sample templates from **Excel Import Center → Download Sample Template** in the app.

## Detection Logic

| Function | Purpose |
|----------|---------|
| `detect_round_tripping()` | Matches outgoing/incoming transactions within a configurable day window and amount tolerance |
| `calculate_bank_charge_variance()` | Flags interest rate and bank charge mismatches |
| `detect_idle_balances()` | Identifies excess cash with no recent activity |
| `verify_authorized_signatories()` | Compares approvers against signatory master data |
| `calculate_security_posture()` | Combines checklist completion and open findings into a 0–100 score |

## Settings

Configure thresholds under **Settings**:

- Round-tripping time window and amount tolerance
- Idle balance and idle days thresholds
- Bank charge and interest variance thresholds
- Cybersecurity risk and checklist targets

Use **Reset Demo Data** to restore sample datasets.

## Security Note

This application uses **demo/sample data only**. It does not include offensive-security tools, exploit code, or real attack instructions. It is designed for monitoring, audit, and educational demonstration purposes.

## License

Demonstration project — suitable for academic and portfolio use.
