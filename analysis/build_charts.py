"""Generation retries per chart, read from the T1.0 L1L2L3L4 output JSONs."""
import json
import pandas as pd
from config import GEN_DIR


def retries() -> pd.Series:
    js = (json.load(open(f)) for f in sorted(GEN_DIR.glob("*_0.json")))
    return pd.Series({j["chart"]: j["retries_needed"] for j in js})


def final_attempts() -> pd.DataFrame:
    """Per chart, for the attempt that produced the image: was TEXT output allowed, and was any text returned?"""
    js = (json.load(open(f)) for f in sorted(GEN_DIR.glob("*_0.json")))
    return pd.DataFrame({j["chart"]: {"text_allowed": "TEXT" in j["attempts"][-1]["modalities"],
                                      "text_returned": bool(j["attempts"][-1]["response_text"].strip()),
                                      "retries": j["retries_needed"]} for j in js}).T
