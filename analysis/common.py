"""Shared helpers: consensus table with chart info, chart-level bootstrap, tables and figures."""
import warnings
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
from IPython.display import display, Markdown
from build_charts import retries
from config import (BOOT_N, SEED, LEVELS, ELEMENTS, ELEMENT_ORDER,
                    CHART_TYPE_ORDER, DIFFICULTY_ORDER)
from load import load_all

INK, INK2 = "#191919", "#666666"
RETRY_ORDER = ["0 retries", "1 retry", "2+ retries"]

plt.rcParams.update({"font.size": 14, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "white"})


def consensus() -> pd.DataFrame:
    """Adjudicated L1-L3 rows plus the number of generation retries (from the generation JSONs)."""
    a = load_all()["agree"]
    a = a[a.outcome.notna()].copy()
    a["retries"] = pd.cut(a.chart_ID.map(retries()), [-1, 0, 1, 99], labels=RETRY_ORDER).astype(str)
    return a


def groupings(d: pd.DataFrame) -> dict:
    """The four breakdowns used by both preservation and error analysis: name -> panels of (title, rows)."""
    def by(col, order):
        return [(f"{v}  ({d[d[col] == v].chart_ID.nunique()} charts)", d[d[col] == v]) for v in order if (d[col] == v).any()]
    return {
        "by_level": [("", [(l, d[d.level == l]) for l in LEVELS] + [("All", d)])],
        "by_element": [(l, [(e, d[d.element == e]) for e in ELEMENTS[l]]) for l in LEVELS],
        "by_retries": [("", by("retries", RETRY_ORDER))],
        "by_type_and_difficulty": [("chart type", by("type", CHART_TYPE_ORDER)),
                                   ("difficulty", by("difficulty", DIFFICULTY_ORDER))],
    }


def render(fig):
    """Show the figure in the notebook; nothing is written to disk."""
    display(fig)
    plt.close(fig)


def stacked(panels, col, colors, light_text, title, note) -> pd.DataFrame:
    """Horizontal 100% stacked bars of `col`, one bar per group. Returns the counts."""
    heights = [len(rows) for _, rows in panels]
    fig, axs = plt.subplots(len(panels), 1, figsize=(12, 0.62 * sum(heights) + 0.5 * len(panels) + 1.8),
                            gridspec_kw={"height_ratios": heights}, sharex=True, squeeze=False, layout="constrained")
    table = []
    for ax, (ptitle, rows) in zip(axs[:, 0], panels):
        for y, (label, d) in enumerate(rows):
            counts = d[col].value_counts().reindex(list(colors), fill_value=0)
            n, left = int(counts.sum()), 0.0
            table.append({"panel": ptitle, "group": label, "n": n, **counts.to_dict()})
            for c, v in counts.items():
                if not v:
                    continue
                w = v / n
                ax.barh(y, w, left=left, height=0.74, color=colors[c], edgecolor="white", linewidth=1.5)
                if w >= 0.06:
                    ax.text(left + w / 2, y, f"{v} · {w:.0%}" if w >= 0.12 else f"{v}", ha="center", va="center",
                            fontsize=12, color="white" if c in light_text else INK)
                left += w
            ax.text(1.01, y, f"n = {n}", va="center", fontsize=12, color=INK2)
        ax.set_yticks(range(len(rows)), [r[0] for r in rows])
        ax.set_ylim(len(rows) - 0.5, -0.5)
        ax.set_xlim(0, 1)
        ax.tick_params(length=0)
        ax.set_title(ptitle, loc="left", fontsize=14, fontweight="bold")
    axs[-1, 0].xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    fig.suptitle(title, x=0.01, ha="left", fontsize=17)
    fig.legend(handles=[Patch(color=v, label=k) for k, v in colors.items()], loc="outside lower center",
               ncol=min(len(colors), 5), frameon=False, fontsize=12, title=note, title_fontsize=11)
    render(fig)
    return pd.DataFrame(table)


def md_table(df: pd.DataFrame) -> str:
    rows = [list(map(str, df.columns))] + [["---"] * len(df.columns)] + df.astype(str).values.tolist()
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def show(text):
    display(Markdown(text))


class ChartBootstrap:
    """% agreement and Cohen's kappa with 95% CIs from resampling whole charts."""

    def __init__(self, charts):
        self.charts = list(charts)
        draws = np.random.default_rng(SEED).integers(0, len(self.charts), (BOOT_N, len(self.charts)))
        self.W = np.stack([np.bincount(d, minlength=len(self.charts)) for d in draws])

    def run(self, chart, a, b):
        labels = sorted(set(a) | set(b))
        ai, bi = pd.Categorical(a, labels).codes, pd.Categorical(b, labels).codes
        ci = pd.Categorical(chart, self.charts).codes
        cms = np.zeros((len(self.charts), len(labels), len(labels)))
        np.add.at(cms, (ci, ai, bi), 1)

        def stats(m):
            n = m.sum((-1, -2))
            po = np.trace(m, axis1=-1, axis2=-2) / n
            pe = (m.sum(-1) * m.sum(-2)).sum(-1) / n ** 2
            with np.errstate(invalid="ignore", divide="ignore"):
                return po, (po - pe) / (1 - pe)

        with np.errstate(invalid="ignore", divide="ignore"):
            pct, kappa = stats(cms.sum(0))
            bp, bk = stats(np.einsum("bc,cij->bij", self.W, cms))
        out = {"n": int(cms.sum()), "pct": float(pct), "kappa": float(kappa)}
        out["pct_lo"], out["pct_hi"] = np.nanpercentile(bp, [2.5, 97.5])
        with warnings.catch_warnings():  # kappa is undefined if every resample has one label
            warnings.simplefilter("ignore", RuntimeWarning)
            out["kappa_lo"], out["kappa_hi"] = np.nanpercentile(bk, [2.5, 97.5])
        return out
