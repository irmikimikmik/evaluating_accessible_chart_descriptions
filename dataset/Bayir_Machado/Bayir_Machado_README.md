### Supplemental Material

For our work, we require a chart, its description, and a BLV rating. We process Lundgard and Satyanarayan's dataset to adapt it to our setting.:
- Charts (https://vis.csail.mit.edu/pubs/vis-text-model/data/visualizations/): 50 charts in PNG format across 3 domains (academics, business, and journalism), 3 difficulty levels (easy, medium, difficult), and 3 types (bar, line, scatter). Only 15 of these are rated by BLV individuals, so we disregard 35 of them and keep only the 15 rated charts in `visualizations/`.
- Descriptions (https://vis.csail.mit.edu/pubs/vis-text-model/data/corpus_sentences_labeled.json): The chart descriptions for the 15 charts, written by 10-16 sighted individuals for each chart (collected across 92 sighted individuals). Lundgard and Satyanarayan note that participant descriptions often didn’t cover all four levels, or mixed levels in a way that couldn’t be separated for a ranking task. So they “curated and collated sentences from multiple participant-authored descriptions” into exemplars, with each one containing a single semantic level. Hence, each chart contains one final description, curated by merging multiple descriptions by sighted people. The description also has a categorization of its sentences in terms of the 4 semantic levels.
- BLV ratings (https://vis.csail.mit.edu/pubs/vis-text-model/data/evaluation/blind_rankings_text.csv): 15 charts, each of which is rated by 30 BLV individuals.

#### Contents

- `visualizations/`: the 15 charts listed above, copied unchanged from `../Lundgard_Satyanarayan/visualizations/` (file names are `<chart ID>_<type>_<difficulty>_<domain>.png`).
- `derived/`: data we derived from the BLV rankings in `../Lundgard_Satyanarayan/blind_rankings_numeric.csv` and `blind_rankings_text.csv`.
  - `blv_rankings_long.csv`: one row per participant, chart and description (2,250 rows = 30 BLV participants × 15 charts × 5 descriptions).
    - `participant`: anonymous ID, `P01`–`P30`.
    - `chart`: chart ID.
    - `level`: the description's semantic level (`L1`–`L4`) or `distractor`.
    - `raw_rank`: the rank the participant gave it (1 = least useful, 5 = most useful).
    - `score`: `raw_rank - 1`, so higher is better (4 = ranked most useful, 0 = ranked least useful; the distractor always gets 0).
  - `chart_descriptions.csv`: the descriptions BLV readers ranked, one row per chart (15 rows). The distractor is left out.
    - `chart`: chart ID.
    - `title`: the chart's title, taken from the quoted phrase after "entitled" in the L1 description.
    - `L1`, `L2`, `L3`, `L4`: the description text shown to readers at each semantic level. Column order in the survey is L1–L4, which matches the sentence labels in the corpus.
  - `blv_preferred_descriptions.csv`: one row per chart (15 rows) with the description BLV readers preferred.
    - `chart`, `type`, `difficulty`, `topic`: chart ID and its attributes (`topic` is the domain: academic, business or journalism).
    - `preferred_level`: the level with the highest mean `score` across the 30 participants. `runner_up_level` is the second highest.
    - `mean_score`: mean `score` of the preferred level.
    - `margin`: `mean_score` of the preferred level minus that of the runner-up.
    - `p_preferred_is_top`: probability that the preferred level truly has the highest mean score. The estimation method is not documented here.
    - `readers_ranking_it_first`: share of the 30 participants who ranked the preferred level most useful (`score` 4).
    - `kendall_w`: Kendall's W (agreement among participants), computed over the four levels L1–L4 only, excluding the distractor.
    - `preferred_text`, `runner_up_text`, `l1_text`: the description text of the preferred level, the runner-up level, and L1.
    - `image`: path to the chart in `visualizations/`, relative to the repository root.
