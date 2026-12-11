"""1. Inter-rater agreement (irmak vs angela): aggregated, per level, per element."""
import matplotlib.pyplot as plt
import pandas as pd
from config import ISSUE, ISSUE_CAUSES, CAUSE_GROUP, LEVELS, ELEMENTS
from common import ChartBootstrap, render, md_table, show, INK, INK2
from load import load_all

BLUE = "#257de0"


def row(label, r):
    return {"what": label, "n": r["n"], "% agree": f"{r['pct']:.0%}",
            "kappa [95% CI]": f"{r['kappa']:.2f} [{r['kappa_lo']:.2f}, {r['kappa_hi']:.2f}]"}


def dots(items, key, title, xlabel):
    """Dot + CI per item. key = 'kappa' or 'pct'."""
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(items) + 1.5))
    for y, (label, r) in enumerate(items):
        if r is None:  # group header
            continue
        ax.plot([r[f"{key}_lo"], r[f"{key}_hi"]], [y, y], color=BLUE, lw=2.5, alpha=0.4)
        ax.plot(r[key], y, "o", ms=10, color=BLUE)
        ax.text(1.04, y, f"{r[key]:.0%}" if key == "pct" else f"{r[key]:.2f}", va="center", fontsize=13)
    ax.set_yticks(range(len(items)), [l for l, _ in items])
    for t, (_, r) in zip(ax.get_yticklabels(), items):
        t.set_fontweight("bold" if r is None else "normal")
    ax.set_ylim(len(items) - 0.5, -0.5)
    ax.set_xlim(-0.05 if key == "kappa" else 0, 1)
    if key == "pct":
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.grid(axis="x", color="#e3e3e3")
    ax.tick_params(length=0)
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_title(title, loc="left", fontsize=17)
    render(fig)


def paired():
    p = load_all()["paired"]
    p["oi"], p["oa"] = p.outcome_i, p.outcome_a
    return p, ChartBootstrap(sorted(p.chart_ID.unique()))


def aggregated():
    p, bs = paired()
    bi, ba = p.oi.isin(ISSUE).astype(str), p.oa.isin(ISSUE).astype(str)
    c = p[p.oi.isin(ISSUE) & p.oa.isin(ISSUE) & p.cause_i.isin(ISSUE_CAUSES) & p.cause_a.isin(ISSUE_CAUSES)]
    items = [("outcome (5 labels)", bs.run(p.chart_ID, p.oi, p.oa)),
             ("outcome (issue vs not)", bs.run(p.chart_ID, bi, ba)),
             ("cause (5 labels)", bs.run(c.chart_ID, c.cause_i, c.cause_a)),
             ("cause (description vs model)", bs.run(c.chart_ID, c.cause_i.map(CAUSE_GROUP), c.cause_a.map(CAUSE_GROUP)))]
    dots(items, "kappa", "Inter-rater agreement, all charts", "Cohen's κ (line = 95% CI)")
    show(md_table(pd.DataFrame([row(*x) for x in items])))


def per_level():
    p, bs = paired()
    items = [(l, bs.run(d.chart_ID, d.oi, d.oa)) for l in LEVELS for d in [p[p.level == l]]]
    dots(items, "kappa", "Outcome agreement per level", "Cohen's κ (line = 95% CI)")
    show(md_table(pd.DataFrame([row(*x) for x in items])))


def per_element(charts=None):
    """charts: list of chart IDs to restrict to; default all."""
    p, bs = paired()
    if charts:
        p = p[p.chart_ID.isin(charts)]
        bs = ChartBootstrap(sorted(p.chart_ID.unique()))
    n = p.chart_ID.nunique()
    items, rows = [], []
    for l in LEVELS:
        rs = [(e, bs.run(d.chart_ID, d.oi, d.oa)) for e in ELEMENTS[l] for d in [p[p.element == e]]]
        rs.sort(key=lambda x: -x[1]["pct"])
        items += [(l, None)] + rs
        rows += [{"level": l, "element": e, "% agree": f"{r['pct']:.0%}"} for e, r in rs]
    dots(items, "pct", "Outcome agreement per element" + (f" ({', '.join(charts)})" if charts else ""), f"% of {n} charts with the same label (line = 95% CI)")
    show(md_table(pd.DataFrame(rows)))
