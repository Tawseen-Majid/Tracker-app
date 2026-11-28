"""Regenerates contracts/openapi.yaml from the FastAPI app. Run from the repo root:

    cd backend && JWT_SECRET=x python ../scripts/export_openapi.py

Changing the contract is a scaffold change: it needs review from every member (see CODEOWNERS).
"""

import os
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path.cwd()))
os.environ.setdefault("JWT_SECRET", "openapi-export-only")
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from app.main import app  # noqa: E402

out = Path(__file__).resolve().parent.parent / "contracts" / "openapi.yaml"
out.write_text(yaml.safe_dump(app.openapi(), sort_keys=True, allow_unicode=True))
print(f"wrote {out}")
