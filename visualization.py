"""Generate life-cycle figures and an appendix table from the model inputs.

Run from the project directory with ``python visualization.py``.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Iterable

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from helper_functions import DataStream, run_pathway
from pathways import TRANSPORT_PATHWAY_GROUPS


LIFE_CYCLE_STAGES = ["production", "maintenance", "wtt", "ttw", "eol"]
STAGE_LABELS = {
    "production": "Production",
    "wtt": "WTT",
    "ttw": "TTW",
    "maintenance": "Maintenance",
    "eol": "EOL",
}
# Exact colours used by the current GUI.
STAGE_COLORS = {
    "production": "#294f78",
    "wtt": "#d09a52",
    "ttw": "#33785f",
    "maintenance": "#cbd5d1",
    "eol": "#53636a",
}

DISTANCE_ORDER = ["short_distance", "average_distance", "long_distance"]
DISTANCE_LABELS = {
    "short_distance": "Short",
    "average_distance": "Average",
    "long_distance": "Long",
}

MACHINE_ORDER = [
    "Chainsaw",
    "Harvester",
    "Forwarder",
    "Tractor with winch",
    "Tractor with trailer",
    "Cable yarder",
    "Truck",
    "Rail",

]
MACHINE_COLORS = {
    "Chainsaw": "#87bff7",
    "Harvester": "#87bff7",
    "Forwarder": "#4f89d9",
    "Tractor with winch": "#e8832a",
    "Tractor with trailer": "#f9da6a",
    "Cable yarder": "#63737b",
    "Truck": "#a7b3b3",
    "Rail": "#d84d2a",

}

EMISSIONS_LABEL = r"GHG Emissions [kg CO$_2$ eq m$^{-3}$]"


def set_thesis_style() -> None:
    """Apply one restrained, publication-oriented style to all figures."""
    sns.set_theme(context="paper", style="whitegrid", font="DejaVu Sans")
    mpl.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 600,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.04,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "axes.edgecolor": "#52635c",
            "axes.linewidth": 0.7,
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "legend.fontsize": 8.0,
            "legend.title_fontsize": 8.2,
            "grid.color": "#dfe8e3",
            "grid.linewidth": 0.55,
            "grid.alpha": 0.75,
        }
    )


def calculate_results(data_dir: str | Path = ".") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read model inputs and calculate results through the existing core API."""
    data_dir = Path(data_dir)
    stream = DataStream(
        use_cases_path=data_dir / "csv_use_cases.csv",
        machines_path=data_dir / "csv_machines.csv",
        materials_path=data_dir / "csv_materials.csv",
        emission_repository_path=data_dir / "csv_emission_repository.csv",
    )
    pathway_rows: list[dict] = []
    machine_rows: list[dict] = []
    materials = stream.get_all_materials()
    factors = stream.get_all_emission_factors()
    for use_case_row in stream.get_all_use_cases():
        pathway_rows.append(
            run_pathway(
                use_case_row,
                stream,
                materials,
                factors,
                machine_results=machine_rows,
            )
        )
    return pd.DataFrame(pathway_rows), pd.DataFrame(machine_rows)


def _machine_role(machine_id: str) -> str:
    """Return the plotted role before pair-wise accessory aggregation."""
    if machine_id.startswith("chainsaw"):
        return "Chainsaw"
    if machine_id.startswith("harvester"):
        return "Harvester"
    if machine_id.startswith("forwarder"):
        return "Forwarder"
    if machine_id.startswith("tractor") and machine_id.endswith("_winch"):
        return "Tractor with winch"
    if machine_id == "forest_winch":
        return "Tractor with winch"
    if machine_id.startswith("tractor") and machine_id.endswith("_trailer"):
        return "Tractor with trailer"
    if machine_id == "forest_trailer":
        return "Tractor with trailer"
    if machine_id.startswith("cable_yarder"):
        return "Cable yarder"
    if machine_id.startswith("truck_") or machine_id.startswith("truck_trailer"):
        return "Truck"
    if machine_id.startswith("rail"):
        return "Rail"
    if machine_id == "intermodal_container":
        return "Rail"
    return machine_id.replace("_", " ").title()


def build_appendix_table(machine_results: pd.DataFrame) -> pd.DataFrame:
    """Create the auditable long table that is the source of both plot types.

    Accessory objects retain their source IDs but share the plotted machine
    label of their parent. Terminal-handling emissions are allocated equally
    to Truck and Rail. This transformation affects presentation only.
    """
    required = {
        "use_case",
        "pathway_id",
        "group",
        "variant",
        "machine_id",
        *LIFE_CYCLE_STAGES,
    }
    missing = required.difference(machine_results.columns)
    if missing:
        raise ValueError(f"machine_results is missing columns: {sorted(missing)}")

    id_columns = ["group", "use_case", "pathway_id", "variant", "machine_id"]
    long_data = machine_results.melt(
        id_vars=id_columns,
        value_vars=LIFE_CYCLE_STAGES,
        var_name="life_cycle_stage",
        value_name="emissions_kgco2e_per_m3",
    )
    long_data["emissions_kgco2e_per_m3"] = pd.to_numeric(
        long_data["emissions_kgco2e_per_m3"], errors="raise"
    )

    regular = long_data[~long_data["machine_id"].str.startswith("terminal_handling")].copy()
    regular["plotted_machine"] = regular["machine_id"].map(_machine_role)
    regular["allocation_share"] = 1.0

    handling = long_data[long_data["machine_id"].str.startswith("terminal_handling")].copy()
    allocated_parts = []
    for role in ("Truck", "Rail"):
        part = handling.copy()
        part["plotted_machine"] = role
        part["allocation_share"] = 0.5
        part["emissions_kgco2e_per_m3"] *= 0.5
        allocated_parts.append(part)

    appendix = pd.concat([regular, *allocated_parts], ignore_index=True)
    appendix = appendix.rename(
        columns={
            "group": "use_case",
            "use_case": "distance_scenario_id",
            "variant": "pathway_variant",
            "machine_id": "source_machine_id",
        }
    )
    appendix["distance_scenario"] = appendix["distance_scenario_id"].map(
        DISTANCE_LABELS
    )
    appendix["life_cycle_stage"] = pd.Categorical(
        appendix["life_cycle_stage"], categories=LIFE_CYCLE_STAGES, ordered=True
    )
    appendix["distance_scenario_id"] = pd.Categorical(
        appendix["distance_scenario_id"], categories=DISTANCE_ORDER, ordered=True
    )
    column_order = [
        "use_case",
        "distance_scenario",
        "distance_scenario_id",
        "pathway_id",
        "pathway_variant",
        "plotted_machine",
        "source_machine_id",
        "life_cycle_stage",
        "allocation_share",
        "emissions_kgco2e_per_m3",
    ]
    return appendix[column_order].sort_values(
        ["use_case", "distance_scenario_id", "pathway_id", "plotted_machine", "life_cycle_stage"]
    ).reset_index(drop=True)


def _grouped_positions(
    rows: pd.DataFrame, pathway_order: list[str]
) -> tuple[np.ndarray, list[float], list[str]]:
    """Create bar positions with visible gaps between distance groups."""
    width = 0.72
    group_gap = 0.72
    positions: list[float] = []
    centres: list[float] = []
    cursor = 0.0
    for distance in DISTANCE_ORDER:
        number = int(
            ((rows["distance_scenario_id"] == distance) & rows["pathway_id"].isin(pathway_order)).sum()
        )
        current = [cursor + index * width for index in range(number)]
        positions.extend(current)
        if current:
            centres.append(float(np.mean(current)))
        cursor += number * width + group_gap
    return np.asarray(positions), centres, [DISTANCE_LABELS[item] for item in DISTANCE_ORDER]


def _ordered_bars(data: pd.DataFrame, pathway_order: list[str]) -> pd.DataFrame:
    frames = []
    for distance in DISTANCE_ORDER:
        part = data[data["distance_scenario_id"] == distance].copy()
        part["pathway_id"] = pd.Categorical(
            part["pathway_id"], categories=pathway_order, ordered=True
        )
        frames.append(part.sort_values("pathway_id"))
    return pd.concat(frames, ignore_index=True)


def _draw_diverging_stack(
    ax: mpl.axes.Axes,
    x: np.ndarray,
    values: pd.DataFrame,
    columns: Iterable[str],
    colors: dict[str, str],
    labels: dict[str, str] | None = None,
) -> None:
    positive_bottom = np.zeros(len(values), dtype=float)
    negative_bottom = np.zeros(len(values), dtype=float)
    for column in columns:
        current = values[column].to_numpy(dtype=float)
        positive = np.clip(current, 0, None)
        negative = np.clip(current, None, 0)
        label = labels.get(column, column) if labels else column
        ax.bar(
            x,
            positive,
            bottom=positive_bottom,
            width=0.58,
            color=colors[column],
            label=label,
            linewidth=0,
            edgecolor="none",
        )
        ax.bar(
            x,
            negative,
            bottom=negative_bottom,
            width=0.58,
            color=colors[column],
            linewidth=0,
            edgecolor="none",
        )
        positive_bottom += positive
        negative_bottom += negative


def _finish_axes(
    ax: mpl.axes.Axes,
    positions: np.ndarray,
    bar_rows: pd.DataFrame,
    group_centres: list[float],
    group_labels: list[str],
    x_axis_label: str = "Distance scenario",
) -> None:
    ax.set_xticks(positions)
    ax.set_xticklabels(bar_rows["pathway_variant"], rotation=28, ha="right")
    ax.set_ylabel(EMISSIONS_LABEL)
    ax.axhline(0, color="#52635c", linewidth=0.75, zorder=3)
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", which="major")
    sns.despine(ax=ax, top=True, right=True)

    transform = ax.get_xaxis_transform()
    for centre, label in zip(group_centres, group_labels):
        ax.text(
            centre,
            -0.23,
            label,
            transform=transform,
            ha="center",
            va="top",
            fontsize=9,
            fontweight="bold",
            color="#18312a",
            clip_on=False,
        )
    ax.set_xlabel(x_axis_label, labelpad=38)


def _export_figure(fig: mpl.figure.Figure, output_stem: Path) -> None:
    output_stem.parent.mkdir(parents=True, exist_ok=True)
    for extension in ("pdf", "svg", "png"):
        fig.savefig(output_stem.with_suffix(f".{extension}"))
    plt.close(fig)


def _unknown_machine_color(label: str) -> str:
    palette = sns.color_palette("colorblind", 10).as_hex()
    digest = hashlib.sha256(label.encode("utf-8")).digest()
    return palette[int.from_bytes(digest[:2], "big") % len(palette)]


def plot_life_cycle_stages(
    appendix: pd.DataFrame,
    group_name: str,
    pathway_order: list[str],
    output_stem: Path,
) -> None:
    subset = appendix[appendix["use_case"] == group_name]
    stage_data = (
        subset.groupby(
            ["distance_scenario_id", "pathway_id", "pathway_variant", "life_cycle_stage"],
            observed=True,
        )["emissions_kgco2e_per_m3"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    bar_rows = _ordered_bars(stage_data, pathway_order)
    positions, centres, labels = _grouped_positions(bar_rows, pathway_order)
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    _draw_diverging_stack(
        ax, positions, bar_rows, LIFE_CYCLE_STAGES, STAGE_COLORS, STAGE_LABELS
    )
    _finish_axes(ax, positions, bar_rows, centres, labels)
    ax.set_title(f"{group_name}: life-cycle stage contributions")
    ax.legend(
        loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False
    )
    fig.subplots_adjust(left=0.12, right=0.79, bottom=0.30, top=0.90)
    _export_figure(fig, output_stem)


def plot_machine_contributions(
    appendix: pd.DataFrame,
    group_name: str,
    pathway_order: list[str],
    output_stem: Path,
) -> None:
    subset = appendix[appendix["use_case"] == group_name]
    machine_data = (
        subset.groupby(
            ["distance_scenario_id", "pathway_id", "pathway_variant", "plotted_machine"],
            observed=True,
        )["emissions_kgco2e_per_m3"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    bar_rows = _ordered_bars(machine_data, pathway_order)
    fixed = {"distance_scenario_id", "pathway_id", "pathway_variant"}
    present = [item for item in MACHINE_ORDER if item in machine_data.columns]
    present += sorted(column for column in machine_data.columns if column not in {*present, *fixed})
    colors = {
        label: MACHINE_COLORS.get(label, _unknown_machine_color(label)) for label in present
    }
    positions, centres, labels = _grouped_positions(bar_rows, pathway_order)
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    _draw_diverging_stack(ax, positions, bar_rows, present, colors)
    _finish_axes(ax, positions, bar_rows, centres, labels)
    ax.set_title(f"{group_name}: machine contributions")
    ax.legend(
        loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, alignment="left"
    )
    fig.subplots_adjust(left=0.12, right=0.76, bottom=0.30, top=0.90)
    _export_figure(fig, output_stem)


def plot_average_distance_machine_stages(
    appendix: pd.DataFrame,
    group_name: str,
    pathway_order: list[str],
    output_stem: Path,
) -> None:
    """Compare average-distance variants side by side within each machine type."""
    subset = appendix[
        (appendix["use_case"] == group_name)
        & (appendix["distance_scenario_id"] == "average_distance")
    ]
    machine_stage_data = (
        subset.groupby(
            ["plotted_machine", "pathway_id", "pathway_variant", "life_cycle_stage"],
            observed=True,
        )["emissions_kgco2e_per_m3"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )

    present_machines = [
        machine
        for machine in MACHINE_ORDER
        if machine in machine_stage_data["plotted_machine"].values
    ]
    present_machines += sorted(
        set(machine_stage_data["plotted_machine"]) - set(present_machines)
    )

    ordered_parts: list[pd.DataFrame] = []
    positions: list[float] = []
    centres: list[float] = []
    cursor = 0.0
    bar_spacing = 0.72
    group_gap = 0.72
    for machine in present_machines:
        part = machine_stage_data[
            machine_stage_data["plotted_machine"] == machine
        ].copy()
        part["pathway_id"] = pd.Categorical(
            part["pathway_id"], categories=pathway_order, ordered=True
        )
        part = part.sort_values("pathway_id")
        current = [cursor + index * bar_spacing for index in range(len(part))]
        positions.extend(current)
        centres.append(float(np.mean(current)))
        cursor += len(part) * bar_spacing + group_gap
        ordered_parts.append(part)

    bar_rows = pd.concat(ordered_parts, ignore_index=True)
    x_positions = np.asarray(positions)
    fig_width = max(7.2, len(bar_rows) * 0.72 + 2.8)
    fig, ax = plt.subplots(figsize=(fig_width, 4.8))
    _draw_diverging_stack(
        ax,
        x_positions,
        bar_rows,
        LIFE_CYCLE_STAGES,
        STAGE_COLORS,
        STAGE_LABELS,
    )
    _finish_axes(
        ax,
        x_positions,
        bar_rows,
        centres,
        present_machines,
        x_axis_label="Machine type",
    )
    ax.set_title(
        f"{group_name}: machine-level life-cycle contributions (average distance)"
    )
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    fig.subplots_adjust(left=0.10, right=0.82, bottom=0.30, top=0.90)
    _export_figure(fig, output_stem)


def create_publication_outputs(
    data_dir: str | Path = ".",
    output_dir: str | Path = "Results/publication_results_life_cycle_stage_emissions",
) -> Path:
    """Calculate data and write all figures and the detailed appendix CSV."""
    set_thesis_style()
    _, machine_results = calculate_results(data_dir)
    appendix = build_appendix_table(machine_results)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    appendix_path = output_dir / "appendix_detailed_results.csv"
    appendix.assign(
        distance_scenario_id=appendix["distance_scenario_id"].astype(str),
        life_cycle_stage=appendix["life_cycle_stage"].astype(str),
    ).to_csv(appendix_path, index=False, encoding="utf-8-sig")

    for group_name, config in TRANSPORT_PATHWAY_GROUPS.items():
        group_dir = output_dir / config["directory"]
        plot_life_cycle_stages(
            appendix,
            group_name,
            config["pathways"],
            group_dir / "life_cycle_stage_comparison",
        )
        plot_machine_contributions(
            appendix,
            group_name,
            config["pathways"],
            group_dir / "machine_contribution_comparison",
        )
        plot_average_distance_machine_stages(
            appendix,
            group_name,
            config["pathways"],
            group_dir / "average_distance_machine_stage_comparison",
        )
    return appendix_path


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create publication-quality LCA figures and appendix data."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("."),
        help="Directory containing the four model CSV files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("Results/publication_results_life_cycle_stage_emissions"),
        help="Directory for PDF/SVG/PNG figures and appendix CSV.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = _parse_args()
    result_path = create_publication_outputs(arguments.data_dir, arguments.output_dir)
    print(f"Created publication figures and appendix table in: {result_path.parent}")
