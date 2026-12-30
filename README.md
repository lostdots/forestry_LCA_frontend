# Forestry LCA

Python model and input data for the forestry life-cycle assessment. The four
`csv_*.csv` files in the repository root are the model inputs.

## Run

From the repository root:

```powershell
python -m pip install -r requirements.txt
python main.py
python visualization.py
python overall_tornado.py
python technology_tornado.py
```

`main.py` calculates the pathway and machine results and the per-scenario
sensitivity analysis. The other scripts create the publication figures and
cross-scenario sensitivity summaries. For the interactive interface, see
`README_GUI.md`.

## Results

| Directory | Contents |
| --- | --- |
| `Results/use_cases_results/` | Pathway and machine totals, plus per-scenario diagrams |
| `Results/sensitivity_analysis/` | Machine-level and grouped parameter sensitivity for each pathway group |
| `Results/sensitivity_summary/` | Overall and technology-group tornado charts and ranking CSV files |
| `Results/publication_results_life_cycle_stage_emissions/` | Life-cycle-stage figures and detailed appendix data |

`Results/results_pathways.csv` contains the pathway totals for all 33
pathway/distance combinations. Tornado charts show changes relative to each
scenario's baseline; they are not aggregated emission totals.

The frontend keeps its three Pathway Creator images in the repository root.
Run the interface with `python -m streamlit run gui_app.py`.
