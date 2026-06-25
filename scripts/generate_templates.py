"""Generate sample_templates.xlsx on first setup."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.excel_utils import create_sample_templates

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "sample_data" / "sample_templates.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(create_sample_templates())
    print(f"Created {out}")
