"""Export separate tornado diagrams for electrified, conventional and innovative LCA paths.

Innovative includes the two explicitly named innovative paths and all three
autonomous paths. Each pathway/distance scenario has equal weight within its
technology group. An inapplicable parameter contributes zero in that scenario.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from overall_tornado import DEFAULT_SOURCE, ROOT, aggregate, draw, load_grouped_results


OUTPUT_DIR = ROOT / "Results" / "sensitivity_summary" / "technology_tornado"
VARIANT_GROUPS = {
    "Electrified": "electrified",
    "Conventional": "conventional",
    "Innovative": "innovative",
    "Low autonomy": "innovative",
    "Partly autonomous": "innovative",
    "High autonomy": "innovative",
}
TITLES = {
    "electrified": "Sensitivity | Electrified pathways",
    "conventional": "Sensitivity | Conventional pathways",
    "innovative": "Sensitivity | Innovative pathways",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()
    if args.top < 1:
        parser.error("--top must be at least 1")

    results, scenarios = load_grouped_results(args.source)
    unknown = set(scenarios["variant"]) - set(VARIANT_GROUPS)
    if unknown:
        raise ValueError(f"Unassigned variants: {sorted(unknown)}")
    results["technology_group"] = results["variant"].map(VARIANT_GROUPS)
    scenarios["technology_group"] = scenarios["variant"].map(VARIANT_GROUPS)
    if results["technology_group"].isna().any():
        raise ValueError("Some sensitivity rows have no technology group")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    rankings = []
    for group in ("electrified", "conventional", "innovative"):
        group_results = results[results["technology_group"] == group]
        group_scenarios = scenarios[scenarios["technology_group"] == group]
        summary = aggregate(group_results, group_scenarios)
        summary.insert(0, "technology_group", group)
        rankings.append(summary)
        output = args.output_dir / f"tornado_{group}"
        summary.to_csv(output.with_suffix(".csv"), index=False)
        draw(summary, output, args.top, len(group_scenarios), TITLES[group])
        print(f"{group}: {len(group_scenarios)} scenarios / "
              f"{group_scenarios['pathway'].nunique()} pathways")
        print(summary[["rank", "parameter_label", "range_percentage_points",
                       "applicable_scenarios"]].head(args.top).to_string(index=False))

    pd.concat(rankings, ignore_index=True).to_csv(
        args.output_dir / "all_rankings.csv", index=False
    )


if __name__ == "__main__":
    main()
