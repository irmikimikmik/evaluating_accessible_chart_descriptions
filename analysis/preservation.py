"""2. Preservation analysis (original vs regenerated), adjudicated consensus. n/a elements are left out."""
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle, Patch
from config import (ELEMENTS, ELEMENT_ORDER, ELEMENT_LEVEL, LEVELS, OUTCOMES, ISSUE, OUTCOME_COLORS,
                    CAUSE_LETTER, CHART_TYPE_ORDER, BLV_DIR)
from build_charts import final_attempts
from common import consensus, groupings, stacked, render, md_table, show, INK, INK2
from load import load_all, chart_meta

LIGHT_TEXT = {"lost", "fabricated"}
DIFF_ABBR = {"easy": "easy", "medium": "med.", "hard": "hard"}
TITLES = {"by_level": "Preservation per level", "by_element": "Preservation per element",
          "by_retries": "Preservation by number of generation retries",
          "by_type_and_difficulty": "Preservation by chart type and difficulty"}


def heatmap(F, meta):
    a = F["agree"].set_index(["chart_ID", "element"])  # no repeated instances in current data
    assert a.index.is_unique, "heatmap expects one row per (chart, element); extend for instances"
    meta = meta.copy()
    meta["t"] = meta.type.map({t: i for i, t in enumerate(CHART_TYPE_ORDER)})
    meta = meta.sort_values(["t", "chart_ID"]).reset_index(drop=True)
    charts = meta.chart_ID.tolist()
    # column x positions with a gap between type groups
    xs, x, prev = {}, 0.0, None
    for r in meta.itertuples():
        if prev is not None and r.type != prev:
            x += 0.45
        xs[r.chart_ID] = x
        x += 1
        prev = r.type
    # row y positions with a gap between levels
    ys, y, prev = {}, 0.0, None
    for e in ELEMENT_ORDER:
        if prev is not None and ELEMENT_LEVEL[e] != prev:
            y += 0.35
        ys[e] = y
        y += 1
        prev = ELEMENT_LEVEL[e]
    W, H = x, y
    fig, ax = plt.subplots(figsize=(14.5, 9))
    ax.set_xlim(-0.05, W + 0.05)
    ax.set_ylim(H + 0.05, -1.6)
    ax.axis("off")
    adj = meta.set_index("chart_ID").adjudicated
    for c in charts:
        for e in ELEMENT_ORDER:
            r = a.loc[(c, e)]
            kw = dict(xy=(xs[c] + 0.04, ys[e] + 0.04), width=0.92, height=0.92)
            if not adj[c] or pd.isna(r.outcome):
                ax.add_patch(Rectangle(**kw, facecolor="#f4f4f4", edgecolor="#c9c9c9", hatch="///", linewidth=0))
                continue
            ax.add_patch(Rectangle(**kw, facecolor=OUTCOME_COLORS[r.outcome], edgecolor="none"))
            if r.outcome in ISSUE and r.cause in CAUSE_LETTER:
                ax.text(xs[c] + 0.5, ys[e] + 0.53, CAUSE_LETTER[r.cause], ha="center", va="center", fontsize=15, fontweight="bold",
                        color="white" if r.outcome in LIGHT_TEXT else INK)
            elif r.outcome in ISSUE:  # issue without a valid cause
                ax.text(xs[c] + 0.5, ys[e] + 0.53, "?", ha="center", va="center", fontsize=15, fontweight="bold", color=INK2)
    # row labels + level headers
    for e in ELEMENT_ORDER:
        ax.text(-0.2, ys[e] + 0.5, e, ha="right", va="center", fontsize=14, color=INK)
    for l in LEVELS:
        es = ELEMENTS[l]
        ax.plot([-3.55, -3.55], [ys[es[0]] + 0.1, ys[es[-1]] + 0.9], color="#999999", lw=2, clip_on=False)
        ax.text(-3.75, (ys[es[0]] + ys[es[-1]] + 1) / 2, l, ha="right", va="center", fontsize=17, fontweight="bold", color=INK)
    # column labels + type headers
    for r in meta.itertuples():
        ax.text(xs[r.chart_ID] + 0.5, -0.2, r.chart_ID, ha="center", va="bottom", fontsize=13, color=INK)
        ax.text(xs[r.chart_ID] + 0.5, -0.62, DIFF_ABBR[r.difficulty], ha="center", va="bottom", fontsize=11, color=INK2)
    for t in CHART_TYPE_ORDER:
        cs = meta[meta.type == t].chart_ID
        if cs.empty:
            continue
        x0, x1 = xs[cs.iloc[0]] + 0.04, xs[cs.iloc[-1]] + 0.96
        ax.plot([x0, x1], [-1.15, -1.15], color="#999999", lw=2, clip_on=False)
        done = adj[cs].all()
        ax.text((x0 + x1) / 2, -1.28, t + ("" if done else "  (pending)"), ha="center", va="bottom", fontsize=16,
                fontweight="bold", color=INK if done else INK2)
    # legend
    hs = [Patch(facecolor=OUTCOME_COLORS[o], label=o, edgecolor="#cccccc" if o == "n/a" else "none") for o in OUTCOMES]
    leg = ax.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.45, -0.03), ncol=6, frameon=False, title="outcome (colour)",
                    handlelength=1.4, columnspacing=1.4, fontsize=13, title_fontsize=13)
    ax.add_artist(leg)
    key = "   ".join(f"{v} = {k}" for k, v in CAUSE_LETTER.items())
    ax.text(W / 2 - 1.0, H + 2.35, "cause (letter, issue cells only):  " + key, ha="center", va="top", fontsize=13, color=INK,
            transform=ax.transData, clip_on=False)
    ax.set_title("Consensus outcome per element and chart (regenerated vs original)", fontsize=18, loc="left", x=-0.28, y=1.0, pad=36)
    render(fig)


def breakdown(name):
    """name: by_level, by_element, by_retries or by_type_and_difficulty."""
    a = consensus()
    d = a[a.outcome != "n/a"]
    colors = {o: OUTCOME_COLORS[o] for o in OUTCOMES if o != "n/a"}
    t = stacked(groupings(d)[name], "outcome", colors, LIGHT_TEXT, TITLES[name], "n = applicable elements")
    t.insert(3, "% preserved", (t.preserved / t.n).map("{:.0%}".format))
    show(md_table(t if t.panel.any() else t.drop(columns="panel")))


def overview():
    F = load_all()
    heatmap(F, chart_meta(F))


def usefulness_vs_preservation():
    """Blind readers' average usefulness score per level beside the share of that level's elements preserved."""
    r = pd.read_csv(BLV_DIR / "blv_rankings_long.csv")
    useful = r[r.level.isin(LEVELS)].groupby("level").score.mean()  # 1 = least, 4 = most useful
    a = consensus()
    kept = a[a.outcome != "n/a"].groupby("level").outcome.agg(lambda s: (s == "preserved").mean())

    fig, axs = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True, layout="constrained")
    panels = [(axs[0], useful, "#257de0", "How useful readers find it", "average score (1 = least, 4 = most)", (1, 4), "{:.2f}"),
              (axs[1], kept, OUTCOME_COLORS["preserved"], "How much is preserved", "share of applicable elements", (0, 1), "{:.0%}")]
    for ax, v, color, title, xlabel, (lo, hi), fmt in panels:
        v = v.reindex(LEVELS)
        ax.barh(LEVELS, v - lo, left=lo, color=color, height=0.7)
        for y, x in enumerate(v):
            ax.text(x + (hi - lo) * 0.02, y, fmt.format(x), va="center")
        ax.set_xlim(lo, hi)
        ax.set_title(title, loc="left")
        ax.set_xlabel(xlabel, color=INK2)
        ax.tick_params(length=0)
    axs[1].xaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    axs[0].invert_yaxis()
    render(fig)
    show(md_table(pd.DataFrame({"level": LEVELS, "usefulness (1-4)": useful.reindex(LEVELS).map("{:.2f}".format).values,
                                "% preserved": kept.reindex(LEVELS).map("{:.0%}".format).values})))


def by_text_modality():
    """Preservation for charts whose final attempt allowed TEXT output vs image only."""
    info = final_attempts()
    a = consensus()
    d = a[a.outcome != "n/a"]
    allowed = d.chart_ID.map(info.text_allowed).astype(bool)
    rows = [(f"{label}  ({x.chart_ID.nunique()} charts)", x)
            for label, x in [("image only", d[~allowed]), ("text allowed", d[allowed])]]
    colors = {o: OUTCOME_COLORS[o] for o in OUTCOMES if o != "n/a"}
    t = stacked([("", rows)], "outcome", colors, LIGHT_TEXT, "Preservation: was text output allowed?", "n = applicable elements")
    t.insert(3, "% preserved", (t.preserved / t.n).map("{:.0%}".format))
    show(md_table(t.drop(columns="panel")))
    per = []
    for c, r in info[info.text_allowed.astype(bool)].iterrows():
        x = d[d.chart_ID == c]
        per.append({"chart": c, "retries": r.retries, "text actually returned": "yes" if r.text_returned else "no",
                    "preserved": f"{(x.outcome == 'preserved').sum()} of {len(x)}"})
    show(md_table(pd.DataFrame(per)))
