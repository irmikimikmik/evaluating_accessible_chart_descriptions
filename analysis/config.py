"""Shared constants and paths for the annotation analysis. Inputs are read-only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Annotation inputs: data/annotations/ if it exists, else manual_annotations/.
_CANDIDATE_DIRS = [ROOT / "data" / "annotations", ROOT / "manual_annotations"]
ANNOT_DIR = next((d for d in _CANDIDATE_DIRS if d.exists()), _CANDIDATE_DIRS[-1])
_NAMES = {
    "irmak": ["irmak.csv", "Irmak_annotations.csv"],
    "angela": ["angela.csv", "Angela_annotations.csv"],
    "agree": ["agreements.csv"],
}


def annot_path(who: str) -> Path:
    for n in _NAMES[who]:
        if (ANNOT_DIR / n).exists():
            return ANNOT_DIR / n
    raise FileNotFoundError(f"no {who} file in {ANNOT_DIR} (tried {_NAMES[who]})")


GEN_DIR = ROOT / "outputs" / "gemini-2.5-flash-image" / "T1.0" / "L1L2L3L4"

# ---- vocabularies -------------------------------------------------------------------------
ELEMENTS = {
    "L1": ["chart type", "encoding channels", "title", "axis ranges", "labels", "colors"],
    "L2": ["descriptive statistics", "extrema", "outliers", "correlations", "point-wise comparisons"],
    "L3": ["complex trends", "pattern synthesis", "exceptions"],
}
ELEMENT_LEVEL = {e: l for l, es in ELEMENTS.items() for e in es}
ELEMENT_ORDER = [e for es in ELEMENTS.values() for e in es]
LEVELS = ["L1", "L2", "L3"]

OUTCOMES = ["preserved", "altered", "lost", "fabricated", "n/a"]
ISSUE = ["altered", "lost", "fabricated"]
OK = ["preserved", "n/a"]
CAUSES = ["stated", "not stated", "underspecified", "conflicting", "not rendered", "model supplied", "blank"]
CAUSE_GROUP = {
    "not stated": "description", "underspecified": "description", "conflicting": "description",
    "not rendered": "model", "model supplied": "model",
}
# Causes valid on an issue row (altered/lost/fabricated)
ISSUE_CAUSES = list(CAUSE_GROUP)
CAUSE_LETTER = {"not stated": "S", "underspecified": "U", "conflicting": "C",
                "not rendered": "R", "model supplied": "M"}

CHART_TYPE_ORDER = ["bar", "line", "scatter"]
DIFFICULTY_ORDER = ["easy", "medium", "hard"]

# Colour-blind-validated (dataviz skill validator, --pairs all, light mode)
OUTCOME_COLORS = {"preserved": "#00b894", "altered": "#f2a600", "lost": "#ec4647",
                  "fabricated": "#6a4ce2", "n/a": "#eeeeee"}
CAUSE_COLORS = {"not stated": "#8fd39b", "underspecified": "#3fa95c", "conflicting": "#17702f",
                "not rendered": "#f2a0c6", "model supplied": "#d9558f"}

BOOT_N = 5000
SEED = 20261201

# Blind-reader rankings, written by notebooks/01_blv_preferences.ipynb
BLV_DIR = ROOT / "dataset" / "Bayir_Machado" / "derived"
