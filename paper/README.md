# Manuscript build

IEEEtran journal manuscript: `main.tex` (target journal: IEEE Access), `references.bib`, `figures/`, compiled `Journal_Manuscript.pdf`.
The previous draft is archived in `archive/2026-12-21/paper/`.

```bash
python reports/run_experiments.py   # ~4 min: writes reports/results/*.json (all numbers come from here)
python paper/make_tables.py         # number macros + tables -> paper/generated.tex, paper/table_*.tex
python paper/make_figures.py        # charts at final printed width -> paper/figures/fig_*.pdf
python paper/build_bib.py           # references.bib from paper/ref_metadata.json (Crossref-verified records)
cd paper && latexmk -pdf main.tex && cp main.pdf Journal_Manuscript.pdf
python paper/count_words.py         # per-section word counts (texcount, number macros expanded)
```
