# Chart Reconstruction as a Faithfulness Signal for Accessible Descriptions

For blind and low-vision (BLV) readers a text description is often the only access to a chart, but descriptions are usually evaluated by how useful readers find them, not by whether they let a reader form an accurate picture of the chart. We test faithfulness with a round trip: regenerate a chart from its description alone, compare it with the original, and map the differences to the semantic levels of [Lundgard & Satyanarayan (2022)](https://vis.csail.mit.edu/pubs/vis-text-model/).

**RQ1.** How faithfully can a chart be regenerated from a description covering all semantic levels?
**RQ2.** Is the content blind readers ranked most useful (L2 and L3) preserved?

## Method

1. **Data.** The 15 charts (bar, line, scatter at easy, medium and hard difficulty) from Lundgard & Satyanarayan that blind readers ranked, with one description per chart and level, L1–L4 (`dataset/`).
2. **Generation.** Each chart's L1–L4 description, concatenated, is the only input to `gemini-2.5-flash-image` (temperature 1, one stateless request, fixed prompt in `scripts/generate_charts.py`). Image output only at first; if no chart comes back after three tries we also allow text output and keep retrying. Every attempt is logged in `outputs/`.
3. **Annotation.** Two annotators compare each original and regenerated chart on 14 visually identifiable elements: 6 at L1 (chart type, encoding channels, title, axis ranges, labels, colors), 5 at L2 (descriptive statistics, extrema, outliers, correlations, point-wise comparisons) and 3 at L3 (complex trends, pattern synthesis, exceptions). L4 is not annotated because it has no visual counterpart. They agree on a consensus label for every element (`manual_annotations/agreements.csv`).
   - **Preservation analysis.** Each element is *preserved*, *altered*, *lost*, *fabricated* or *n/a*.
   - **Error analysis.** For altered, lost or fabricated elements, the cause is either on the description side (*not stated*, *underspecified*, *conflicting*) or the model side (*not rendered*, *model supplied*).
4. **Analysis.** Inter-rater agreement (percent agreement and Cohen's κ with chart-level bootstrap CIs), then preservation and error breakdowns per level, element, number of retries, and chart type and difficulty, compared with how useful blind readers found each level.

## Layout

| Folder | Contents |
|---|---|
| `dataset/` | Source data from Lundgard & Satyanarayan, and our 15-chart subset with derived tables (see its README) |
| `scripts/` | `generate_charts.py`, which regenerates charts from descriptions |
| `outputs/` | Regenerated charts and a JSON log of every attempt, by model and temperature. The annotated charts are `T1.0/L1L2L3L4`; a temperature 0 run (`T0.0`) was also generated, and 3 of its charts never came back, so it is not analysed |
| `manual_annotations/` | Each annotator's labels and the consensus (`agreements.csv`) |
| `analysis/` | Code for the annotation analysis |
| `notebooks/` | Results (see [notebooks/README.md](notebooks/README.md)) |

## Running it

**Analysis:** open the notebooks in `notebooks/`. It needs Python 3 with `pandas`, `numpy`, `scipy`, `matplotlib` and Jupyter. `python analysis/load.py` prints consistency checks on the annotation files.

**Generation** (needs the `google-genai` package and an API key):

```sh
export GEMINI_API_KEY=...
python scripts/generate_charts.py --dry-run
python scripts/generate_charts.py --model gemini-2.5-flash-image
```
