# Analysis notebooks

Analysis of Lundgard & Satyanarayan's blind-reader rank-choice data (`dataset/Lundgard_Satyanarayan`), as groundwork for testing whether the descriptions BLV readers prefer carry enough information to regenerate the chart.

| Notebook | Question |
|---|---|
| `01_blv_preferences.ipynb` | Which semantic level do BLV readers rank most useful, per chart and overall? How firm is the "preferred description" for each chart? Writes `dataset/Bayir_Machado/derived/`. |
| `02_description_content_vs_reconstruction.ipynb` | What do the ranked descriptions contain (structure vs data vs interpretation), and is the preferred one enough to redraw the chart? |
| `03_readers_and_stated_needs.ipynb` | Who are the 30 readers, does background explain preferences, and what do they say a useful description needs? |
| `04_original_vs_regenerated.ipynb` | How close is the chart regenerated from the full L1–L4 description to the original? Side-by-side viewer (original left, regenerated right, description below) with prev/next, dropdown and arrow-key navigation across the 15 charts. |

`blv_data.py` holds the shared loading code, palette and plotting style. The survey is read from the **text** CSV; Likert answers are recoded from their text labels because the numeric file's Likert codes are scrambled.

Requirements: Python 3 with `pandas`, `numpy`, `scipy`, `matplotlib`, and Jupyter. Run the notebooks from this folder; they are independent of each other apart from sharing `blv_data.py`.
