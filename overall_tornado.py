"""Summarize grouped sensitivity across all LCA scenarios.

Each pathway/use-case pair has equal weight. A parameter absent from a scenario
has zero effect there. The bars show mean percentage changes from the scenario
baselines, not a new combined physical LCA result.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DEFAULT_SOURCE = ROOT / "Results" / "sensitivity_analysis"
DEFAULT_OUTPUT = ROOT / "Results" / "sensitivity_summary" / "overall_tornado"
SOURCE_NAME = "sensitivity_grouped_parameters.csv"


def load_grouped_results(source: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    paths = sorted(source.glob(f"*/Grouped/{SOURCE_NAME}"))
    if not paths:
        raise FileNotFoundError(f"No grouped sensitivity CSVs found under {source}")

    frames = []
    for path in paths:
        frame = pd.read_csv(path, sep=";", decimal=",", encoding="utf-8-sig")
        frame["source_group"] = path.relative_to(source).parts[0]
        frames.append(frame)
    results = pd.concat(frames, ignore_index=True)
    scenario_cols = ["source_group", "pathway", "variant", "use_case"]
    scenario_keys = results[scenario_cols].drop_duplicates()
    if results.duplicated(scenario_cols + ["parameter_label"]).any():
        raise ValueError("Duplicate parameter rows found within a scenario")
    if scenario_keys.duplicated(["pathway", "use_case"]).any():
        raise ValueError("A pathway/use-case pair appears in multiple source groups")
    for column in ("low_change_percent", "high_change_percent"):
        if not np.isfinite(results[column]).all():
            raise ValueError(f"Non-finite values in {column}")
    return results, scenario_keys


def aggregate(results: pd.DataFrame, scenarios: pd.DataFrame) -> pd.DataFrame:
    n = len(scenarios)
    summary = (
        results.groupby("parameter_label", as_index=False)
        .agg(
            low_mean_percent=("low_change_percent", lambda x: x.sum() / n),
            high_mean_percent=("high_change_percent", lambda x: x.sum() / n),
            applicable_scenarios=("parameter_label", "size"),
        )
    )
    summary["total_scenarios"] = n
    summary["range_percentage_points"] = (
        summary["high_mean_percent"] - summary["low_mean_percent"]
    ).abs()
    summary = summary.sort_values(
        ["range_percentage_points", "parameter_label"], ascending=[False, True]
    ).reset_index(drop=True)
    summary.insert(0, "rank", np.arange(1, len(summary) + 1))
    return summary


def draw(
    summary: pd.DataFrame,
    output: Path,
    top_n: int,
    scenario_count: int,
    title: str = "Overall sensitivity across all use cases",
) -> None:
    plot = summary.head(top_n).iloc[::-1]
    labels = plot["parameter_label"].tolist()
    low = plot["low_mean_percent"].to_numpy()
    high = plot["high_mean_percent"].to_numpy()
    left = np.minimum(low, high)
    width = np.abs(high - low)
    y = np.arange(len(plot))

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(12.8, 7.2))
    fig.subplots_adjust(left=0.35, right=0.95, top=0.82, bottom=0.17)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.barh(y, width, left=left, height=0.64, color="#3e8b78")
    ax.axvline(0, color="#263a35", lw=1.5)
    ax.set_yticks(y, labels)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.grid(axis="x", color="#dce6e2", lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.set_xlabel("Mean change in GHG emissions vs. baseline (%)", labelpad=10)
    fig.text(0.04, 0.955, title,
             fontsize=21, fontweight="bold", va="top", color="#1d302a")
    fig.text(0.04, 0.885,
             f"Grouped parameters  |  {scenario_count} equally weighted scenarios  |  Low / high input values",
             fontsize=11, color="#50635d")

    maximum = max(np.max(np.abs(np.r_[low, high])), 1)
    pad = max(0.9, maximum * 0.045)
    ax.set_xlim(min(left.min() - 2 * pad, -pad), max((left + width).max() + 3 * pad, pad))
    fig.text(0.04, 0.055,
             "Ranked by low-to-high span. Parameters absent from a scenario count as 0% there.",
             fontsize=10, color="#50635d")
    for extension in ("png", "svg", "pdf"):
        fig.savefig(output.with_suffix(f".{extension}"), dpi=300, facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()
    if args.top < 1:
        parser.error("--top must be at least 1")
    results, scenarios = load_grouped_results(args.source)
    summary = aggregate(results, scenarios)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.output.with_suffix(".csv"), index=False)
    draw(summary, args.output, args.top, len(scenarios))
    print(f"{len(scenarios)} scenarios, {len(summary)} parameters")
    print(summary.head(args.top).to_string(index=False))
    print(f"Saved {args.output}.png/.svg/.pdf/.csv")


if __name__ == "__main__":
    main()
