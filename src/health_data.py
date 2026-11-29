"""Load and prepare OptiHealth 360's synthetic reference datasets."""
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
EXPECTED_FILES = {
    "country": "country.csv",
    "date": "date.csv",
    "health_system": "health_system.csv",
    "health_performance": "fact_health_performance.csv",
    "workforce": "workforce.csv",
}


def load_reference_tables(raw_dir: Path | str | None = None) -> Dict[str, pd.DataFrame]:
    """Read the five supplied source tables, preserving UTF-8 BOM compatibility."""
    source_dir = Path(raw_dir) if raw_dir is not None else RAW_DATA_DIR
    resolved = {}
    for key, filename in EXPECTED_FILES.items():
        candidates = [filename]
        if key == "health_performance":
            candidates.append("health_performance.csv")  # legacy/app-friendly filename
        found = next((source_dir / name for name in candidates if (source_dir / name).exists()), None)
        if found is None:
            raise FileNotFoundError(
                f"Missing source CSV for '{key}'. Expected one of {candidates} in {source_dir}."
            )
        resolved[key] = pd.read_csv(found, encoding="utf-8-sig")
    return resolved


def build_performance_frame(tables: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Join performance to quarter, region and country reference dimensions."""
    performance = tables["health_performance"].copy()
    dates = tables["date"][
        ["date_id", "quarter_start_date", "year", "quarter", "year_quarter", "pandemic_phase"]
    ].copy()
    systems = tables["health_system"][
        ["system_id", "country_id", "system_code", "system_name", "area_type", "population_thousands", "hospitals_count"]
    ].copy()
    countries = tables["country"][
        ["country_id", "country_name", "iso3", "who_region", "income_group"]
    ].copy()

    frame = performance.merge(dates, on="date_id", how="left", validate="many_to_one")
    frame = frame.merge(systems, on=["system_id", "country_id"], how="left", validate="many_to_one")
    frame = frame.merge(countries, on="country_id", how="left", validate="many_to_one")
    frame["quarter_start_date"] = pd.to_datetime(frame["quarter_start_date"], errors="coerce")
    return frame


def _weighted_mean(frame: pd.DataFrame, column: str) -> float:
    valid = frame[[column, "population_thousands"]].dropna()
    if valid.empty:
        return float("nan")
    weights = valid["population_thousands"].astype(float).clip(lower=0)
    if weights.sum() <= 0:
        return float(valid[column].mean())
    return float(np.average(valid[column].astype(float), weights=weights))


def _aggregate_rows(frame: pd.DataFrame, metrics: list[str]) -> dict:
    if frame.empty:
        return {metric: float("nan") for metric in metrics}
    return {metric: _weighted_mean(frame, metric) for metric in metrics}


def build_recommendation_context(
    tables: Dict[str, pd.DataFrame],
    country_name: str,
    region_name: str,
    selected_year: int,
) -> dict:
    """Build selected geography values, baseline and sample-relative benchmarks."""
    frame = build_performance_frame(tables)
    metrics = ["ed_4hr_pct", "elective_wait_weeks", "icu_occupancy_pct", "beds_per_1000"]
    scoped = frame[frame["country_name"] == country_name].copy()
    if region_name != "All regions (country aggregate)":
        scoped = scoped[scoped["system_name"] == region_name]

    period_pool = scoped[scoped["year"] <= int(selected_year)].copy()
    if period_pool.empty:
        raise ValueError("No performance observations are available for this selection and year.")
    latest_date = period_pool["quarter_start_date"].max()
    current_rows = period_pool[period_pool["quarter_start_date"] == latest_date]
    current = _aggregate_rows(current_rows, metrics)

    baseline_rows = scoped[scoped["pandemic_phase"] == "Pre-Pandemic"].copy()
    if not baseline_rows.empty:
        quarter_values = [
            _aggregate_rows(qframe, metrics)
            for _, qframe in baseline_rows.groupby("date_id")
        ]
        baseline_frame = pd.DataFrame(quarter_values)
        baseline = {metric: float(baseline_frame[metric].mean()) for metric in metrics}
    else:
        baseline = {metric: float("nan") for metric in metrics}

    quarter_sample = frame[frame["date_id"] == int(current_rows["date_id"].iloc[0])]
    performance_benchmarks = {
        metric: {
            "q25": float(quarter_sample[metric].quantile(0.25)),
            "median": float(quarter_sample[metric].median()),
            "q75": float(quarter_sample[metric].quantile(0.75)),
        }
        for metric in metrics if quarter_sample[metric].notna().any()
    }

    workforce = tables["workforce"].merge(
        tables["health_system"][
            ["system_id", "country_id", "system_name", "population_thousands"]
        ],
        on=["system_id", "country_id"], how="left", validate="many_to_one"
    ).merge(
        tables["country"][["country_id", "country_name"]],
        on="country_id", how="left", validate="many_to_one"
    )
    workforce = workforce[
        (workforce["country_name"] == country_name)
        & (workforce["survey_year"] <= int(selected_year))
    ].copy()
    if region_name != "All regions (country aggregate)":
        workforce = workforce[workforce["system_name"] == region_name]

    workforce_metrics = [
        "doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct",
        "burnout_index", "international_recruit_pct"
    ]
    if workforce.empty:
        workforce_current = {m: float("nan") for m in workforce_metrics}
        workforce_year = None
        workforce_benchmarks = {}
    else:
        workforce_year = int(workforce["survey_year"].max())
        workforce_rows = workforce[workforce["survey_year"] == workforce_year]
        workforce_current = _aggregate_rows(workforce_rows, workforce_metrics)
        all_workforce = tables["workforce"].merge(
            tables["health_system"][["system_id", "population_thousands"]],
            on="system_id", how="left", validate="many_to_one"
        )
        all_workforce = all_workforce[all_workforce["survey_year"] == workforce_year]
        workforce_benchmarks = {
            metric: {
                "q25": float(all_workforce[metric].quantile(0.25)),
                "median": float(all_workforce[metric].median()),
                "q75": float(all_workforce[metric].quantile(0.75)),
            }
            for metric in workforce_metrics if all_workforce[metric].notna().any()
        }

    return {
        "country_name": country_name,
        "region_name": region_name,
        "period_label": str(current_rows["year_quarter"].iloc[0]),
        "selected_year": int(selected_year),
        "regions_in_scope": int(current_rows["system_id"].nunique()),
        "current": current,
        "baseline": baseline,
        "performance_benchmarks": performance_benchmarks,
        "workforce_current": workforce_current,
        "workforce_benchmarks": workforce_benchmarks,
        "workforce_year": workforce_year,
        "data_origin": "synthetic country/region-level hackathon dataset",
    }
