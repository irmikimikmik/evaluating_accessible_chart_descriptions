"""Load + normalise the three annotation files and print a validation report.

Key = (chart_ID, level, element, instance); instance is the order of repeated rows for the
same (chart, level, element) within a file. Only L1-L3 and the 14 known elements are kept.
Inputs are never modified.

    python analysis/load.py        # prints the validation report, writes nothing
"""
from __future__ import annotations
import re
import sys
import pandas as pd
from config import (ELEMENT_LEVEL, ELEMENT_ORDER, OUTCOMES, ISSUE, OK, CAUSES, CAUSE_GROUP,
                    annot_path)

KEY = ["chart_ID", "level", "element", "instance"]
# Positional column map (two columns are both headed "notes"; the other headers are long)
POS = {0: "chart_ID", 1: "level", 2: "element", 3: "outcome", 4: "note_outcome", 5: "cause",
       6: "note_cause", 7: "type", 8: "difficulty", 9: "topic"}
EXPECT_HEAD = ["chart_id", "level", "element", "outcome", "notes", "cause", "notes", "type", "difficulty", "topic"]

# ---- tiny helpers ---------------------------------------------------------------------------


def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s).replace(" ", " ")).strip().lower()


def _read(path) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, usecols=range(10))
    head = [re.sub(r"\s*\(.*", "", _norm(c)).replace(".1", "") for c in raw.columns]
    if head != EXPECT_HEAD:
        raise ValueError(f"{path.name}: unexpected header {list(raw.columns)}")
    raw.columns = [POS[i] for i in range(10)]
    raw["_row"] = range(2, len(raw) + 2)  # spreadsheet row number (header = row 1)
    return raw


def load_file(who: str) -> tuple[pd.DataFrame, dict]:
    """Return (clean L1-L3 frame, info about what was dropped / could not be parsed)."""
    path = annot_path(who)
    df = _read(path)
    info = {"file": path.name, "rows_raw": len(df), "dropped_L4": 0, "dropped_stray": [], "unknown": []}
    for c in ["chart_ID", "level", "element", "outcome", "cause", "type", "difficulty", "topic"]:
        df[c] = df[c].map(_norm)
    df["level"] = df["level"].str.upper()
    df["note_outcome"] = df["note_outcome"].str.strip()
    df["note_cause"] = df["note_cause"].str.strip()

    is_l4 = df["level"] == "L4"
    info["dropped_L4"] = int(is_l4.sum())
    df = df[~is_l4]
    stray = ~df["element"].isin(ELEMENT_LEVEL)
    info["dropped_stray"] = [(r.chart_ID, r.level, r.element, r.outcome or "<blank>") for r in df[stray].itertuples()]
    df = df[~stray].copy()
    bad_level = df["level"] != df["element"].map(ELEMENT_LEVEL)
    if bad_level.any():
        info["unknown"] += [f"row {r._row}: element '{r.element}' filed under {r.level}" for r in df[bad_level].itertuples()]

    df["outcome"] = df["outcome"].replace("", pd.NA)
    df["cause"] = df["cause"].replace("", "blank")
    for col, vocab in [("outcome", OUTCOMES), ("cause", CAUSES)]:
        bad = df[df[col].notna() & ~df[col].isin(vocab)]
        info["unknown"] += [f"row {r._row}: {col}='{getattr(r, col)}'" for r in bad.itertuples()]
    if info["unknown"]:
        print(f"[load] {path.name}: unrecognised values -> " + "; ".join(info["unknown"]), file=sys.stderr)
        raise ValueError("fix the unrecognised values listed above (inputs are never edited by this code)")

    df["instance"] = df.groupby(["chart_ID", "level", "element"]).cumcount()
    df["cause_group"] = df["cause"].map(CAUSE_GROUP)  # NaN unless one of the 5 real causes
    df["is_issue"] = df["outcome"].isin(ISSUE)
    df["adjudicated"] = df["outcome"].notna()
    df["element"] = pd.Categorical(df["element"], ELEMENT_ORDER, ordered=True)
    df = df.sort_values(["chart_ID", "element", "instance"]).reset_index(drop=True)
    df["element"] = df["element"].astype(str)
    cols = KEY + ["outcome", "cause", "cause_group", "is_issue", "note_outcome", "note_cause",
                  "type", "difficulty", "topic", "adjudicated", "_row"]
    return df[cols], info


def load_all() -> dict:
    """{'irmak','angela','agree'} -> frames, plus 'paired' (irmak x angela, outer join on KEY), 'info'."""
    out, info = {}, {}
    for who in ["irmak", "angela", "agree"]:
        out[who], info[who] = load_file(who)
    # chart-level metadata: most common non-blank value per chart across all three files;
    # blank cells (e.g. a row where it was not filled in) are filled from it, conflicts are reported.
    allrows = pd.concat([out[w][["chart_ID", "type", "difficulty", "topic"]] for w in out])
    for col in ["type", "difficulty", "topic"]:
        nb = allrows[allrows[col] != ""]
        mode = nb.groupby("chart_ID")[col].agg(lambda s: s.value_counts().index[0])
        for w in out:
            blank = out[w][col] == ""
            info[w].setdefault("meta_filled", []).extend(
                f"{r.chart_ID} {r.level} {r.element} ({col})" for r in out[w][blank].itertuples())
            out[w].loc[blank, col] = out[w].loc[blank, "chart_ID"].map(mode)
        info["meta_conflicts"] = info.get("meta_conflicts", []) + [
            f"{c}: {col} has {sorted(set(g))}" for c, g in nb.groupby("chart_ID")[col] if g.nunique() > 1]
    p = out["irmak"].merge(out["angela"], on=KEY, how="outer", suffixes=("_i", "_a"), indicator=True)
    meta = out["irmak"][KEY + ["type", "difficulty", "topic"]]
    p = p.drop(columns=[c for c in p if c in ("type_i", "type_a", "difficulty_i", "difficulty_a", "topic_i", "topic_a")]) \
         .merge(meta, on=KEY, how="left")
    p["level"] = p["level"].astype(str)
    out["paired"], out["info"] = p, info
    return out


def chart_meta(frames: dict) -> pd.DataFrame:
    """One row per chart: type, difficulty, topic, adjudicated (all L1-L3 consensus rows have an outcome)."""
    a = frames["agree"]
    m = a.groupby("chart_ID").agg(type=("type", "first"), difficulty=("difficulty", "first"),
                                  topic=("topic", "first"), n_rows=("outcome", "size"),
                                  n_filled=("outcome", lambda s: s.notna().sum()))
    m["adjudicated"] = m["n_filled"] == m["n_rows"]
    m["partial"] = (m["n_filled"] > 0) & ~m["adjudicated"]
    return m.reset_index()

# ---- validation -----------------------------------------------------------------------------


def _rows(df, mask):
    return [f"{r.chart_ID} {r.level} {r.element}: {r.outcome} / {r.cause}" for r in df[mask].itertuples()]


def validate(frames: dict) -> tuple[str, dict]:
    """Return (markdown report, counts dict)."""
    L, counts = [], {}

    def block(title, items, note=""):
        counts[title] = len(items)
        L.append(f"- **{title}: {len(items)}**" + (f" {note}" if note else ""))
        L.extend(f"    - {i}" for i in items[:40])
        if len(items) > 40:
            L.append(f"    - … {len(items) - 40} more")

    L.append("### Parsing")
    for who in ["irmak", "angela", "agree"]:
        i = frames["info"][who]
        L.append(f"- `{i['file']}`: {i['rows_raw']} raw rows → {len(frames[who])} kept "
                 f"(dropped {i['dropped_L4']} L4 rows; stray elements: {i['dropped_stray'] or 'none'})")
    filled = [(w, x) for w in ["irmak", "angela", "agree"] for x in frames["info"][w].get("meta_filled", [])]
    L.append(f"- blank type/difficulty/topic cells filled from the same chart's other rows: "
             f"{'; '.join(f'{w}: {x}' for w, x in filled) or 'none'}")
    L.append(f"- chart metadata conflicting across files: {frames['info'].get('meta_conflicts') or 'none'}")
    L.append("")
    L.append("### Per-file consistency checks (L1–L3 rows)")
    for who in ["irmak", "angela", "agree"]:
        d = frames[who]
        L.append(f"\n**{who}**")
        filled = d[d["outcome"].notna()]
        issue, okr = filled[filled.outcome.isin(ISSUE)], filled[filled.outcome.isin(OK)]
        block("issue rows with blank/'stated' cause", _rows(filled, filled.outcome.isin(ISSUE) & filled.cause.isin(["blank", "stated"])))
        block("preserved/n-a rows with a cause (anything but blank; 'stated' is tolerated on preserved)",
              _rows(filled, ((filled.outcome == "preserved") & ~filled.cause.isin(["blank", "stated"])) |
                    ((filled.outcome == "n/a") & (filled.cause != "blank"))))
        block("fabricated + underspecified", _rows(filled, (filled.outcome == "fabricated") & (filled.cause == "underspecified")))
        block("lost + model supplied", _rows(filled, (filled.outcome == "lost") & (filled.cause == "model supplied")))
        block("fabricated + not rendered", _rows(filled, (filled.outcome == "fabricated") & (filled.cause == "not rendered")))
        blank = d[d.outcome.isna()]
        by = blank.groupby("chart_ID").size()
        L.append(f"- rows with blank outcome: {len(blank)}" + (f" (charts: {', '.join(f'{c}×{n}' for c, n in by.items())})" if len(blank) else ""))
        counts[f"{who}: blank outcome rows"] = len(blank)
        dup = d.groupby(["chart_ID", "level", "element"]).size()
        L.append(f"- (chart, level, element) with >1 instance: {int((dup > 1).sum())}")
    L.append("\n### Cross-file key mismatches")
    p = frames["paired"]
    lo, ro = p[p["_merge"] == "left_only"], p[p["_merge"] == "right_only"]
    block("keys only in irmak", [f"{r.chart_ID} {r.level} {r.element} #{r.instance}" for r in lo.itertuples()])
    block("keys only in angela", [f"{r.chart_ID} {r.level} {r.element} #{r.instance}" for r in ro.itertuples()])
    ka, kp = set(map(tuple, frames["agree"][KEY].values)), set(map(tuple, p[KEY].values))
    block("keys in agreements not in annotators", [" ".join(map(str, k)) for k in sorted(ka - kp)])
    block("keys in annotators not in agreements", [" ".join(map(str, k)) for k in sorted(kp - ka)])
    meta = chart_meta(frames)
    L.append("\n### Adjudication status")
    L.append(f"- adjudicated charts ({int(meta.adjudicated.sum())}): {', '.join(meta[meta.adjudicated].chart_ID)}")
    L.append(f"- not adjudicated ({int((~meta.adjudicated).sum())}): {', '.join(meta[~meta.adjudicated].chart_ID)}"
             + (f"; PARTIAL: {', '.join(meta[meta.partial].chart_ID)}" if meta.partial.any() else ""))
    return "\n".join(L), counts


if __name__ == "__main__":
    print(validate(load_all())[0])
