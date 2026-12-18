"""Rule-based thermal comfort analysis and heating system fault detection.

Operates on 1-minute synchronized operational time-series data from a
single-family house in Denmark controlled by an MPC for demand response.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = REPO_ROOT / "data" / "data_synchronized.csv.gz"
DEFAULT_FIGURES_DIR = REPO_ROOT / "figures"


@dataclass(frozen=True)
class RoomColumns:
    """Column names for a single active room in the synchronized dataset."""

    temp: str
    set_point: str
    valve_pos: str


ROOMS: dict[str, RoomColumns] = {
    "kitchen": RoomColumns(
        temp="temp_zt_kitchen",
        set_point="sp_kitchen",
        valve_pos="valvepos_kitchen",
    ),
    "dining_room": RoomColumns(
        temp="temp_zt_diningroom",
        set_point="sp_diningroom",
        valve_pos="valvepos_diningroom",
    ),
    "living_room": RoomColumns(
        temp="temp_zt_livingroom",
        set_point="sp_livingroom",
        valve_pos="valvepos_livingroom",
    ),
}


def load_dataset(path: Path | str = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Load the synchronized heating dataset (.csv or .csv.gz) and parse timestamps."""
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["Timestamps"])
    df["elapsed_time"] = (
        df["timestamp"] - df["timestamp"].iloc[0]
    ).dt.total_seconds() / 60.0
    return df


def _filter_sustained_runs(mask: pd.Series, min_length_exclusive: int) -> pd.Series:
    """Keep only contiguous True runs with length strictly greater than min_length_exclusive."""
    if mask.empty:
        return mask.astype(bool)
    mask_bool = mask.fillna(False).astype(bool)
    groups = (mask_bool != mask_bool.shift()).cumsum()
    run_lengths = mask_bool.groupby(groups).transform("sum")
    return mask_bool & (run_lengths > min_length_exclusive)


def count_events(mask: pd.Series) -> int:
    """Count the number of distinct contiguous True episodes in a boolean mask."""
    if mask.empty:
        return 0
    mask_bool = mask.fillna(False).astype(bool)
    starts = mask_bool & (~mask_bool.shift(fill_value=False))
    return int(starts.sum())


def detect_thermal_discomfort(
    df: pd.DataFrame,
    room_cols: RoomColumns,
    temp_threshold: float = 1.5,
    min_duration_minutes: int = 15,
) -> pd.Series:
    """Flag thermal discomfort: |temp - set_point| > temp_threshold for > min_duration_minutes."""
    exceeded = (df[room_cols.temp] - df[room_cols.set_point]).abs() > temp_threshold
    return _filter_sustained_runs(exceeded, min_duration_minutes)


def detect_valve_ineffectiveness(
    df: pd.DataFrame,
    room_cols: RoomColumns,
    valve_threshold: float = 90.0,
    temp_deficit: float = 1.5,
) -> pd.Series:
    """Flag valve ineffectiveness: valve > 90% while temp is > 1.5°C below set point."""
    return (df[room_cols.valve_pos] > valve_threshold) & (
        (df[room_cols.set_point] - df[room_cols.temp]) > temp_deficit
    )


def detect_controller_instability(
    df: pd.DataFrame,
    room_cols: RoomColumns,
    window_minutes: int = 60,
    max_changes: int = 3,
) -> pd.Series:
    """Flag controller instability: > 3 set-point changes within a 60-minute rolling window."""
    sp_changes = df[room_cols.set_point].diff().abs() > 0
    return sp_changes.rolling(window=window_minutes, min_periods=1).sum() > max_changes


def detect_sensor_fault(
    df: pd.DataFrame,
    room_cols: RoomColumns,
    jump_threshold: float = 5.0,
    flatline_minutes: int = 60,
) -> pd.Series:
    """Flag sensor faults: sudden jumps > 5°C or flatlines lasting > 60 consecutive minutes."""
    diffs = df[room_cols.temp].diff().abs()
    sudden_jumps = diffs > jump_threshold
    flatline_steps = diffs == 0
    sustained_flatlines = _filter_sustained_runs(flatline_steps, flatline_minutes)
    return sudden_jumps | sustained_flatlines


def detect_overheating(
    df: pd.DataFrame,
    room_cols: RoomColumns,
    temp_excess: float = 1.5,
    valve_threshold: float = 10.0,
) -> pd.Series:
    """Flag overheating: temp exceeds set point by > 1.5°C while valve is < 10% open."""
    return (df[room_cols.temp] > df[room_cols.set_point] + temp_excess) & (
        df[room_cols.valve_pos] < valve_threshold
    )


RuleSpec = tuple[str, str, str, Callable[[pd.DataFrame, RoomColumns], pd.Series]]

RULES: list[RuleSpec] = [
    (
        "Thermal Discomfort",
        "thermal_discomfort",
        "Thermal Discomfort Period",
        detect_thermal_discomfort,
    ),
    (
        "Valve Ineffectiveness",
        "valve_ineffectiveness",
        "Valve Ineffectiveness Fault",
        detect_valve_ineffectiveness,
    ),
    (
        "Controller Instability",
        "controller_instability",
        "Controller Instability Fault",
        detect_controller_instability,
    ),
    (
        "Sensor Fault",
        "sensor_fault",
        "Sensor Fault",
        detect_sensor_fault,
    ),
    (
        "Overheating",
        "overheat",
        "Overheating Fault",
        detect_overheating,
    ),
]


def evaluate_all_rules(
    df: pd.DataFrame,
    rooms: Mapping[str, RoomColumns] = ROOMS,
) -> pd.DataFrame:
    """Compute summary statistics (minutes, hours, %, event count) for every room and rule."""
    total_rows = len(df)
    records = []
    for room_name, room_cols in rooms.items():
        for rule_name, _, _, rule_fn in RULES:
            mask = rule_fn(df, room_cols)
            flagged_min = int(mask.sum())
            records.append(
                {
                    "room": room_name.replace("_", " ").title(),
                    "rule": rule_name,
                    "flagged_minutes": flagged_min,
                    "flagged_hours": round(flagged_min / 60.0, 1),
                    "pct_of_period": round(
                        (flagged_min / total_rows * 100.0) if total_rows else 0.0, 2
                    ),
                    "events": count_events(mask),
                }
            )
    return pd.DataFrame(records)


def plot_detection(
    df: pd.DataFrame,
    room_name: str,
    room_cols: RoomColumns,
    mask: pd.Series,
    rule_label: str,
    marker_label: str,
    save_path: Path | None = None,
    show: bool = True,
) -> plt.Figure:
    """Plot room temperature, set point, and detected fault/discomfort markers over calendar dates."""
    x = df["timestamp"] if "timestamp" in df.columns else df["elapsed_time"]
    flagged = df.loc[mask]
    x_flagged = (
        flagged["timestamp"] if "timestamp" in df.columns else flagged["elapsed_time"]
    )

    fig, ax = plt.subplots(figsize=(16, 6))
    ax.plot(
        x,
        df[room_cols.temp],
        label="Room Temperature (°C)",
        color="#d62728",
        linewidth=1.0,
    )
    ax.plot(
        x,
        df[room_cols.set_point],
        label="Set Point Temperature (°C)",
        color="#1f77b4",
        linestyle="--",
        linewidth=1.0,
    )
    if not flagged.empty:
        ax.scatter(
            x_flagged,
            flagged[room_cols.temp],
            color="#2ca02c",
            label=marker_label,
            s=18,
            zorder=5,
        )

    pretty_room = room_name.replace("_", " ").title()
    ax.set_title(f"{rule_label} — {pretty_room}", fontsize=13, fontweight="bold")
    ax.set_ylabel("Temperature (°C)")
    if "timestamp" in df.columns:
        ax.set_xlabel("Date")
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d, %Y"))
        fig.autofmt_xdate()
    else:
        ax.set_xlabel("Elapsed Time (minutes)")

    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="best")
    fig.tight_layout()

    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig


def generate_all_figures(
    df: pd.DataFrame,
    figures_dir: Path | str = DEFAULT_FIGURES_DIR,
    rooms: Mapping[str, RoomColumns] = ROOMS,
) -> list[Path]:
    """Generate and save all room x rule time-series plots to figures_dir."""
    out_dir = Path(figures_dir)
    saved: list[Path] = []
    for room_name, room_cols in rooms.items():
        for rule_name, file_prefix, marker_label, rule_fn in RULES:
            mask = rule_fn(df, room_cols)
            out_path = out_dir / f"{file_prefix}_{room_name}.png"
            plot_detection(
                df=df,
                room_name=room_name,
                room_cols=room_cols,
                mask=mask,
                rule_label=rule_name,
                marker_label=marker_label,
                save_path=out_path,
                show=False,
            )
            saved.append(out_path)
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run heating system fault detection rules and optionally regenerate plots."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_PATH,
        help="Path to synchronized CSV or CSV.GZ dataset.",
    )
    parser.add_argument(
        "--figures-dir",
        type=Path,
        default=DEFAULT_FIGURES_DIR,
        help="Output directory for generated PNG figures.",
    )
    parser.add_argument(
        "--save-figures",
        action="store_true",
        help="Regenerate all room x rule figures in --figures-dir.",
    )
    args = parser.parse_args()

    df = load_dataset(args.data)
    summary = evaluate_all_rules(df)
    print(summary.to_string(index=False))

    if args.save_figures:
        saved = generate_all_figures(df, args.figures_dir)
        print(f"\nSaved {len(saved)} figures to {args.figures_dir}")


if __name__ == "__main__":
    main()
