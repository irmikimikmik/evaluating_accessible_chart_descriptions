"""Generation retries per chart, read from the T1.0 L1L2L3L4 output JSONs."""
import json
import pandas as pd
from config import GEN_DIR


def retries() -> pd.Series:
    js = (json.load(open(f)) for f in sorted(GEN_DIR.glob("*_0.json")))
    return pd.Series({j["chart"]: j["retries_needed"] for j in js})
