# Loads the WHOOP CSV exports, cleans them, and merges them into one daily table.

from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"

# Columns that come in as text and need to become real timestamps
TIME_COLUMNS = ["Cycle start time", "Cycle end time", "Sleep onset", "Wake onset",
                "Workout start time", "Workout end time"]


def _read_csv(filename):
    """Read one WHOOP export file and parse its timestamp columns."""
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Missing '{filename}' in {DATA_DIR}. Export your WHOOP data "
            f"(Settings > Data Export) and place the CSV files in that folder."
        )
    df = pd.read_csv(path)
    for col in TIME_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def load_raw_data():
    """Load all four WHOOP CSVs, keeping them separate for the Data Explorer page."""
    return {
        "physiological_cycles": _read_csv("physiological_cycles.csv"),
        "sleeps": _read_csv("sleeps.csv"),
        "workouts": _read_csv("workouts.csv"),
        "journal_entries": _read_csv("journal_entries.csv"),
    }


def assign_workouts_to_cycles(workouts, physiological_cycles):
    """
    workouts.csv ships its own 'Cycle start/end time' columns, but they don't
    line up with physiological_cycles.csv's cycle boundaries (fewer than 1%
    match exactly). Physiological cycles are contiguous with no gaps, so
    instead we match each workout to the cycle it actually happened in using
    its real 'Workout start time'.
    """
    cycles = physiological_cycles[["Cycle start time"]].sort_values("Cycle start time")
    workouts = workouts.drop(columns=["Cycle start time", "Cycle end time"], errors="ignore")
    workouts = workouts.sort_values("Workout start time")
    return pd.merge_asof(workouts, cycles, left_on="Workout start time",
                          right_on="Cycle start time", direction="backward")


def aggregate_workouts(workouts):
    """
    Collapse multiple workouts on the same physiological cycle into one row,
    so joining workouts onto the daily table doesn't duplicate daily rows.
    Must return a DataFrame with one row per "Cycle start time".
    """
    # Duration and calories are additive across workouts; strain is logarithmic
    # so summing would overstate the day (two hard workouts don't double the
    # toll the way two hours do), so we take the hardest single workout instead.
    workouts = workouts.dropna(subset=["Cycle start time"])
    summary = workouts.groupby("Cycle start time").agg(
        **{
            "Total workout duration (min)": ("Duration (min)", "sum"),
            "Total workout calories (cal)": ("Energy burned (cal)", "sum"),
            "Max workout strain": ("Activity Strain", "max"),
            "Workout count": ("Activity name", "count"),
            "Activities": ("Activity name", lambda names: ", ".join(names)),
        }
    )
    return summary.reset_index()


def build_daily_dataframe():
    """Join physiological cycles with aggregated workouts into one daily table."""
    raw = load_raw_data()
    daily = raw["physiological_cycles"].copy()
    daily = daily.sort_values("Cycle start time").reset_index(drop=True)

    workouts_assigned = assign_workouts_to_cycles(raw["workouts"], daily)
    workout_summary = aggregate_workouts(workouts_assigned)
    daily = daily.merge(workout_summary, on="Cycle start time", how="left")

    # Days with no workout should show 0, not a missing value, for the numeric
    # workout columns we just added.
    workout_cols = [c for c in workout_summary.columns if c != "Cycle start time"]
    numeric_workout_cols = daily[workout_cols].select_dtypes("number").columns
    daily[numeric_workout_cols] = daily[numeric_workout_cols].fillna(0)

    daily["date"] = daily["Cycle start time"].dt.date
    return daily, raw
