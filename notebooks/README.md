# Analysis notebooks

The study asks how faithfully a chart can be regenerated from a description covering all semantic levels (RQ1), and whether the content blind readers ranked most useful (L2 and L3) is preserved (RQ2). Notebooks 01–03 analyse Lundgard & Satyanarayan's blind-reader rank-choice data (`dataset/Lundgard_Satyanarayan`) as groundwork. Notebook 04 compares original and regenerated charts by eye, and 05–07 analyse our annotations of them.

| Notebook | Question |
|---|---|
| `01_blv_preferences.ipynb` | Which semantic level do BLV readers rank most useful, per chart and overall? How firm is the "preferred description" for each chart? Writes `dataset/Bayir_Machado/derived/`. |
| `02_description_content_vs_reconstruction.ipynb` | What do the ranked descriptions contain (structure vs data vs interpretation), and is the preferred one enough to redraw the chart? |
| `03_readers_and_stated_needs.ipynb` | Who are the 30 readers, does background explain preferences, and what do they say a useful description needs? |
| `04_original_vs_regenerated.ipynb` | How close is the chart regenerated from the full L1–L4 description to the original? Side-by-side viewer (original left, regenerated right, description below) with prev/next, dropdown and arrow-key navigation across the 15 charts. |
| `05_interrater_agreement.ipynb` | How well do the two annotators agree: overall, per level, per element? |
| `06_preservation_analysis.ipynb` | What survives regeneration: per level (also next to how useful readers find each level), per element, per retries, per chart type and difficulty? Ends with a chart × element overview. |
| `07_error_analysis.ipynb` | Why were elements altered, lost or fabricated: per level (also at the readers' preferred level vs the others), per element, per retries, per chart type and difficulty? Ends with the annotators' notes. |

Notebooks 05–07 only display results. Their code is in `../analysis/`, and they read `../manual_annotations/`, the generation logs in `../outputs/` and, for the reader comparisons, the files notebook 01 writes.

`blv_data.py` holds the shared loading code, palette and plotting style. The survey is read from the **text** CSV; Likert answers are recoded from their text labels because the numeric file's Likert codes are scrambled.

Requirements: Python 3 with `pandas`, `numpy`, `scipy`, `matplotlib`, and Jupyter. Run the notebooks from this folder. 01–04 use `blv_data.py` or the dataset directly and 05–07 use `../analysis/`.
