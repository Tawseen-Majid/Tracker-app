"""Fails when the API drifts from contracts/openapi.yaml (the frozen contract)."""

from pathlib import Path

import pytest
import yaml

from app.core.testing import SKIP_REASON, all_parts_implemented
from app.main import app

pytestmark = pytest.mark.skipif(not all_parts_implemented(), reason=SKIP_REASON)

CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml"


def test_api_matches_contract():
    expected = yaml.safe_load(CONTRACT.read_text())
    assert app.openapi() == expected, (
        "The API no longer matches contracts/openapi.yaml. If the change is intended, "
        "regenerate with scripts/export_openapi.py and get every member to review it."
    )


def test_every_route_is_versioned():
    paths = [p for p in app.openapi()["paths"] if p != "/api/health"]
    assert paths and all(p.startswith("/api/v1/") for p in paths)
