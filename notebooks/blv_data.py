"""Loading and plotting helpers shared by the analysis notebooks.

All inputs come from Lundgard & Satyanarayan's released data
(dataset/Lundgard_Satyanarayan). The survey is read from the *text* CSV: its
rankings are identical to the numeric CSV, but the numeric file's Likert codes
are scrambled, so Likert answers are recoded here from their text labels.
"""
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LS_DIR = ROOT / "dataset" / "Lundgard_Satyanarayan"
BM_DIR = ROOT / "dataset" / "Bayir_Machado"
DERIVED_DIR = BM_DIR / "derived"

LEVELS = ["L1", "L2", "L3", "L4"]
LEVEL_NAMES = {
    "L1": "L1 encoded elements",
    "L2": "L2 statistical relations",
    "L3": "L3 perceptual trends",
    "L4": "L4 contextual insight",
}
# Each ranking task has five columns: slots 1-4 are the L1-L4 exemplars, slot 5
# is a description of a different chart (an attention check).
SLOT_TO_LEVEL = {1: "L1", 2: "L2", 3: "L3", 4: "L4", 5: "distractor"}
TASK_PREFIXES = [f"Q{i}.2" for i in range(4, 19)]

LIKERT = {
    "Strongly disagree": 1,
    "Disagree": 2,
    "Somewhat disagree": 3,
    "Neither agree nor disagree": 4,
    "Somewhat agree": 5,
    "Agree": 6,
    "Strongly agree": 7,
}
LIKERT_ITEMS = {
    "Q75": "I understand data visualization concepts",
    "Q83": "I understand statistical concepts",
    "Q76": "Textual descriptions of visualizations are important to me",
    "Q77": "Public information is often inaccessible to me",
    "Q78": "I know existing description guidelines",
}

# Palette from the dataviz skill's reference instance (light mode, validated).
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
LEVEL_COLORS = {"L1": "#86b6ef", "L2": "#3987e5", "L3": "#1c5cab", "L4": "#0d366b"}
ACCENT = "#eb6834"
DIVERGING = ["#2a78d6", "#f0efec", "#e34948"]


def set_style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE, "figure.dpi": 110,
        "font.family": "sans-serif", "font.size": 10,
        "text.color": INK, "axes.labelcolor": INK_2,
        "xtick.color": INK_2, "ytick.color": INK_2,
        "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False,
    })


def load_survey():
    """Return (question_text, responses) from the text CSV, one row per participant."""
    raw = pd.read_csv(LS_DIR / "blind_rankings_text.csv", dtype=str)
    return raw.iloc[0], raw.iloc[1:].reset_index(drop=True)


def load_chart_meta():
    """One row per blind-rated chart: type, difficulty, topic, image path."""
    corpus = json.loads((LS_DIR / "corpus_sentences_labeled.json").read_text())
    qtext, _ = load_survey()
    chart_ids = [re.search(r"\(#(\d{4})\)", qtext[f"{q}_1"]).group(1) for q in TASK_PREFIXES]
    images = {p.name[:4]: p for p in (BM_DIR / "visualizations").glob("*.png")}
    return pd.DataFrame([
        {"chart": c, "task": q, "type": corpus[c]["chart_type"],
         "difficulty": corpus[c]["chart_difficulty"], "topic": corpus[c]["chart_topic"],
         "image": images[c]}
        for q, c in zip(TASK_PREFIXES, chart_ids)
    ]).set_index("chart", drop=False).rename_axis(None)


def load_task_texts():
    """The five descriptions each blind reader saw per chart (slot 5 = distractor)."""
    qtext, _ = load_survey()
    meta = load_chart_meta()
    rows = []
    for chart, task in zip(meta.chart, meta.task):
        for slot, level in SLOT_TO_LEVEL.items():
            rows.append({"chart": chart, "level": level,
                         "text": qtext[f"{task}_{slot}"].split(" - ", 1)[1].strip()})
    return pd.DataFrame(rows)


def load_chart_descriptions():
    """One row per chart: its title and the L1-L4 description texts readers ranked
    (columns L1-L4). The title is the quoted phrase after "entitled" in the L1
    description."""
    texts = load_task_texts()
    wide = texts[texts.level != "distractor"].pivot(index="chart", columns="level", values="text")
    wide = wide.loc[load_chart_meta().chart, LEVELS]
    wide.insert(0, "title", wide.L1.str.extract(r'entitled [“"](.+?)[”"]', expand=False))
    return wide.rename_axis(None, axis=1).reset_index()


def load_rankings():
    """Long table: one row per participant x chart x level.

    Readers ranked five descriptions 1 (least useful) to 5 (most useful). The
    distractor is always ranked 1 (checked in notebook 01), so ``score`` shifts
    the four real descriptions to 1-4, with 4 = most useful.
    """
    _, resp = load_survey()
    meta = load_chart_meta()
    rows = []
    for pid, (_, r) in enumerate(resp.iterrows(), start=1):
        for chart, task in zip(meta.chart, meta.task):
            for slot, level in SLOT_TO_LEVEL.items():
                rows.append({"participant": f"P{pid:02d}", "chart": chart, "level": level,
                             "raw_rank": int(r[f"{task}_{slot}"])})
    df = pd.DataFrame(rows)
    df["score"] = df.raw_rank - 1
    return df


def load_participants():
    """One row per participant with demographics and Likert answers coded 1-7."""
    _, resp = load_survey()
    out = pd.DataFrame({
        "participant": [f"P{i:02d}" for i in range(1, len(resp) + 1)],
        "degree": resp["Q19.2"], "age": resp["Q19.3"],
        "years_in_field": resp["Q19.6"], "screen_reader": resp["Q19.7"],
        "encounter_freq": resp["Q20.1"], "contexts": resp["Q73"],
        "preferred_placement": resp["Q79"],
        "useful_text": resp["Q80"], "barriers_text": resp["Q81"], "comments_text": resp["Q82"],
    })
    for item in LIKERT_ITEMS:
        out[item] = resp[item].map(LIKERT)
    return out


def real_rankings(rankings):
    """Drop the distractor rows."""
    return rankings[rankings.level != "distractor"]


def chart_level_means(rankings):
    """Mean usefulness score per chart (rows, in task order) and level (columns)."""
    return (real_rankings(rankings).groupby(["chart", "level"], sort=False).score.mean()
            .unstack()[LEVELS])


def preferred_levels(rankings):
    """Level with the highest mean score per chart (the 'BLV-preferred' description)."""
    return chart_level_means(rankings).idxmax(axis=1)


def holm(pvalues):
    """Holm-Bonferroni adjusted p-values, in the input order."""
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    adjusted = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[order])
    out = np.empty_like(p)
    out[order] = np.minimum(adjusted, 1)
    return out


def bootstrap_ci(values, n=5000, seed=0, stat=np.mean):
    """Percentile 95% CI of ``stat`` over a 1-D array, resampling its elements."""
    rng = np.random.default_rng(seed)
    values = np.asarray(values)
    draws = [stat(rng.choice(values, size=len(values))) for _ in range(n)]
    return np.percentile(draws, [2.5, 97.5])
