"""3. Error analysis: cause of every altered / lost / fabricated element, adjudicated consensus."""
from config import ISSUE_CAUSES, CAUSE_COLORS, CAUSE_GROUP, LEVELS, BLV_DIR
import pandas as pd
from build_charts import final_attempts
from common import consensus, groupings, stacked, md_table, show

TITLES = {"by_level": "Error causes per level", "by_element": "Error causes per element",
          "by_retries": "Error causes by number of generation retries",
          "by_type_and_difficulty": "Error causes by chart type and difficulty"}
NOTE = "greens = description-side causes, pinks = model-side; n = elements with an issue"


def errors():
    """(applicable elements, elements with an issue and a cause)."""
    a = consensus()
    return a[a.outcome != "n/a"], a[a.is_issue & a.cause.isin(ISSUE_CAUSES)]


def breakdown(name):
    """name: by_level, by_element, by_retries or by_type_and_difficulty."""
    _, d = errors()
    colors = {c: CAUSE_COLORS[c] for c in ISSUE_CAUSES}
    t = stacked(groupings(d)[name], "cause", colors, {"conflicting", "model supplied"}, TITLES[name], NOTE)
    desc = t[[c for c in ISSUE_CAUSES if CAUSE_GROUP[c] == "description"]].sum(axis=1)
    t.insert(3, "% description", (desc / t.n.where(t.n > 0)).map("{:.0%}".format))
    show(md_table(t if t.panel.any() else t.drop(columns="panel")))


def hard_chart_or_weak_description():
    app, d = errors()
    rows = []
    for lvl in ["easy", "medium", "hard"]:
        x, y = app[app.difficulty == lvl], d[d.difficulty == lvl]
        rows.append({"difficulty": lvl, "charts": x.chart_ID.nunique(), "error rate": f"{x.is_issue.mean():.0%}",
                     "description share": f"{(y.cause_group == 'description').mean():.0%}"})
    show(md_table(pd.DataFrame(rows)))


def notes_dump(d):
    L = ["# Consensus notes on errors, grouped by (level, outcome, cause)"]
    for (lv, oc, ca), g in d.groupby(["level", "outcome", "cause"]):
        L.append(f"\n## {lv} · {oc} · {ca} (n={len(g)})\n")
        L += [f"- **{r.chart_ID}** · {r.element}\n    - outcome note: {r.note_outcome or '—'}\n    - cause note: {r.note_cause or '—'}"
              for r in g.itertuples()]
    show("\n".join(L))


def notes():
    notes_dump(errors()[1])


def preferred_vs_other_levels():
    """Causes at each chart's reader-preferred level vs at its other levels (L1-L3 only)."""
    pref = pd.read_csv(BLV_DIR / "blv_preferred_descriptions.csv", dtype={"chart": str}).set_index("chart").preferred_level
    _, d = errors()
    top = d.chart_ID.map(pref)
    skipped = sorted(pref[~pref.isin(LEVELS)].index)  # preferred level was not annotated
    keep = ~d.chart_ID.isin(skipped)
    at = d.level == top
    rows = [("preferred level", d[keep & at]), ("other levels", d[keep & ~at])]
    colors = {c: CAUSE_COLORS[c] for c in ISSUE_CAUSES}
    t = stacked([("", rows)], "cause", colors, {"conflicting", "model supplied"},
                "Error causes: readers' preferred level vs the others", NOTE)
    desc = t[[c for c in ISSUE_CAUSES if CAUSE_GROUP[c] == "description"]].sum(axis=1)
    t.insert(3, "% description", (desc / t.n).map("{:.0%}".format))
    show(md_table(t.drop(columns="panel")))
    mix = d[keep & at].level.value_counts()
    show(f"Left out (readers preferred L4, not annotated): {', '.join(skipped)}. "
         f"Preferred-level errors by level: {', '.join(f'{l} {mix.get(l, 0)}' for l in LEVELS)}.")


def by_text_modality():
    """Error causes for charts whose final attempt allowed TEXT output vs image only."""
    info = final_attempts()
    _, d = errors()
    allowed = d.chart_ID.map(info.text_allowed).astype(bool)
    rows = [(f"{label}  ({x.chart_ID.nunique()} charts)", x)
            for label, x in [("image only", d[~allowed]), ("text allowed", d[allowed])]]
    colors = {c: CAUSE_COLORS[c] for c in ISSUE_CAUSES}
    t = stacked([("", rows)], "cause", colors, {"conflicting", "model supplied"}, "Error causes: was text output allowed?", NOTE)
    desc = t[[c for c in ISSUE_CAUSES if CAUSE_GROUP[c] == "description"]].sum(axis=1)
    t.insert(3, "% description", (desc / t.n).map("{:.0%}".format))
    show(md_table(t.drop(columns="panel")))
    per = []
    for c, r in info[info.text_allowed.astype(bool)].iterrows():
        x = d[d.chart_ID == c]
        per.append({"chart": c, "retries": r.retries, "text actually returned": "yes" if r.text_returned else "no",
                    "errors": len(x), "from description": int((x.cause_group == "description").sum()),
                    "from model": int((x.cause_group == "model").sum())})
    show(md_table(pd.DataFrame(per)))
