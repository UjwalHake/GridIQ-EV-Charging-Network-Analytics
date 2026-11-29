"""Tests verifying single-command reproducibility and dashboard code hygiene."""

from pathlib import Path
import py_compile
import pandas as pd
from gridiq.config import PROCESSED_DIR, PROJECT_ROOT
from run_pipeline import run_pipeline


OUTPUT_FILES = [
    "spatial_units.csv",
    "chargers_clean.csv",
    "chargers_assigned.csv",
    "pois_clean.csv",
    "gridiq_opportunity_score.csv",
    "gridiq_sensitivity_results.csv",
    "gridiq_sensitivity_summary.csv",
    "gridiq_final_recommendations.csv",
    "gridiq_phase_comparison.csv",
    "gridiq_hex_scores.csv",
]


def test_pipeline_reproduces_committed_outputs_exactly(tmp_path: Path) -> None:
    run_pipeline(output_dir=tmp_path)

    for filename in OUTPUT_FILES:
        committed = pd.read_csv(PROCESSED_DIR / filename)
        regenerated = pd.read_csv(tmp_path / filename)
        pd.testing.assert_frame_equal(committed, regenerated)


def test_dashboard_compiles_and_has_no_legacy_hardcoding() -> None:
    app_path = PROJECT_ROOT / "05_Dashboard" / "app.py"
    py_compile.compile(str(app_path), doraise=True)

    source = app_path.read_text(encoding="utf-8")
    forbidden_strings = [
        "PUNE_CENTROIDS",
        "PCMC_CENTROIDS",
        "Secondary Expansion Candidate",
        "Standard Stability",
        "81 spatial units",
        "PCMC Wards (66)",
        "Vahan RTO Data",
    ]
    for marker in forbidden_strings:
        assert marker not in source, f"Found stale hard-coded reference in app.py: {marker}"


def test_dashboard_renders_without_errors() -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PROJECT_ROOT / "05_Dashboard" / "app.py"), default_timeout=15)
    at.run()
    assert not at.exception
    assert len(at.error) == 0
    assert len(at.tabs) == 3
    metric_map = {m.label: m.value for m in at.metric}
    assert metric_map.get("Pune Wards in View") == "58 / 58"
    assert metric_map.get("Spatial Units Scored") == "58 Wards"
    assert metric_map.get("Monte Carlo / Grid") == "1,000 / 36"
    assert "All 5 baseline Top-5 wards stay in Top 5" in at.info[0].value

    # Verify changing weights dynamically recomputes the live stability message
    road_btn = next(b for b in at.button if "Road Access Focus" in b.label)
    road_btn.click().run()
    assert not at.exception
    assert "25%/55%/20%" in at.info[0].value
    assert "4 of 5 baseline Top-5 wards hold" in at.info[0].value


def test_docs_and_portfolio_separated_and_free_of_stale_claims() -> None:
    assert not (PROJECT_ROOT / "index.html").exists()
    assert not (PROJECT_ROOT / "Google_Data_Analytics_Certificate_Ujwal_Hake.pdf").exists()
    assert (PROJECT_ROOT / "portfolio" / "index.html").exists()
    assert (PROJECT_ROOT / "portfolio" / "Google_Data_Analytics_Certificate_Ujwal_Hake.pdf").exists()

    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    portfolio = (PROJECT_ROOT / "portfolio" / "index.html").read_text(encoding="utf-8")
    for text_label, body in (("README.md", readme), ("portfolio/index.html", portfolio)):
        for stale in ("81 spatial units", "PCMC Ward 54", "MCDM/AHP", "100% Rank Stability", "1,846", "6,531"):
            assert stale not in body, f"Found stale claim '{stale}' in {text_label}"
