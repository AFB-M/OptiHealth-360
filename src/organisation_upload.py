"""CSV template, validation and insight helpers for organisation-level uploads."""
from __future__ import annotations

import re
from typing import Tuple

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "organisation_name",
    "facility_name",
    "unit_name",
    "unit_type",
    "reporting_period",
    "activity_count",
    "doctors_fte",
    "nurses_fte",
]
OPTIONAL_COLUMNS = [
    "required_doctors_fte",
    "required_nurses_fte",
    "staffed_beds",
    "occupied_beds",
    "icu_beds_available",
    "icu_beds_occupied",
    "ed_attendances",
    "ed_within_4h_count",
    "elective_wait_weeks",
    "burnout_index",
]
ALL_COLUMNS = REQUIRED_COLUMNS + OPTIONAL_COLUMNS
NUMERIC_COLUMNS = [
    "activity_count", "doctors_fte", "nurses_fte", "required_doctors_fte",
    "required_nurses_fte", "staffed_beds", "occupied_beds", "icu_beds_available",
    "icu_beds_occupied", "ed_attendances", "ed_within_4h_count",
    "elective_wait_weeks", "burnout_index",
]


def make_template() -> pd.DataFrame:
    """Return a header-only template; users populate one row per unit and month."""
    return pd.DataFrame(columns=ALL_COLUMNS)


def make_demo_data() -> pd.DataFrame:
    """Create explicitly fictional rows to demonstrate the upload workflow."""
    rows = [
        ["DEMO ONLY - NOT REAL", "Demo Hospital A", "Emergency Department", "Emergency", "2026-09", 1200, 4.0, 12.0, 4.5, 15.0, None, None, None, None, 1200, 760, None, 76],
        ["DEMO ONLY - NOT REAL", "Demo Hospital B", "Emergency Department", "Emergency", "2026-09", 1000, 5.0, 17.0, 4.0, 14.0, None, None, None, None, 1000, 790, None, 58],
        ["DEMO ONLY - NOT REAL", "Demo Hospital C", "Emergency Department", "Emergency", "2026-09", 950, 4.5, 15.0, 4.0, 14.0, None, None, None, None, 950, 755, None, 55],
        ["DEMO ONLY - NOT REAL", "Demo Hospital D", "Emergency Department", "Emergency", "2026-09", 1500, 5.0, 18.0, 4.5, 16.0, None, None, None, None, 1500, 1180, None, 60],
        ["DEMO ONLY - NOT REAL", "Demo Hospital A", "Emergency Department", "Emergency", "2026-10", 1320, 4.0, 12.0, 4.5, 15.0, None, None, None, None, 1320, 740, None, 78],
        ["DEMO ONLY - NOT REAL", "Demo Hospital B", "Emergency Department", "Emergency", "2026-10", 1080, 5.0, 17.0, 4.0, 14.0, None, None, None, None, 1080, 810, None, 60],
        ["DEMO ONLY - NOT REAL", "Demo Hospital C", "Emergency Department", "Emergency", "2026-10", 1040, 4.5, 15.0, 4.0, 14.0, None, None, None, None, 1040, 800, None, 57],
        ["DEMO ONLY - NOT REAL", "Demo Hospital D", "Emergency Department", "Emergency", "2026-10", 1580, 5.0, 18.0, 4.5, 16.0, None, None, None, None, 1580, 1220, None, 62],
    ]
    return pd.DataFrame(rows, columns=ALL_COLUMNS)


def _normalise_column_names(columns) -> list[str]:
    names = []
    for col in columns:
        clean = str(col).replace("\ufeff", "").strip().lower()
        clean = re.sub(r"[\s\-/]+", "_", clean)
        clean = re.sub(r"[^a-z0-9_]+", "", clean)
        clean = re.sub(r"_+", "_", clean).strip("_")
        names.append(clean)
    return names


def validate_organisation_csv(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame | None, list[str], list[str]]:
    """Validate the canonical organisation upload schema.

    Returns (clean_dataframe, errors, warnings). Optional indicators may be blank.
    Extra columns are ignored with a warning; raw row numbers refer to CSV rows
    after the header (first data row is row 2 in a spreadsheet editor).
    """
    errors: list[str] = []
    warnings: list[str] = []
    if raw_df is None or raw_df.empty:
        return None, ["The uploaded CSV is empty or contains no data rows."], warnings

    df = raw_df.copy()
    df.columns = _normalise_column_names(df.columns)
    duplicated_names = pd.Index(df.columns)[pd.Index(df.columns).duplicated()].unique().tolist()
    if duplicated_names:
        return None, ["Duplicate column names after normalisation: " + ", ".join(duplicated_names)], warnings

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return None, ["Missing required column(s): " + ", ".join(missing)], warnings

    extras = [col for col in df.columns if col not in ALL_COLUMNS]
    if extras:
        warnings.append("Unused extra column(s) were ignored: " + ", ".join(extras))
    df = df[[col for col in ALL_COLUMNS if col in df.columns]].copy()
    for col in OPTIONAL_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[ALL_COLUMNS]

    text_columns = ["organisation_name", "facility_name", "unit_name", "unit_type", "reporting_period"]
    for col in text_columns:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
        bad_rows = (df[col].isna()).to_numpy().nonzero()[0]
        for idx in bad_rows:
            errors.append(f"Row {idx + 2}: '{col}' is required and cannot be blank.")

    organisation_values = df["organisation_name"].dropna().unique().tolist()
    if len(organisation_values) > 1:
        errors.append("Each upload must contain data for one organisation only. Split different organisations into separate CSV files.")

    period_ok = df["reporting_period"].fillna("").str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])")
    for idx in (~period_ok).to_numpy().nonzero()[0]:
        errors.append(f"Row {idx + 2}: reporting_period must use YYYY-MM format, for example 2026-09.")

    for col in NUMERIC_COLUMNS:
        original = df[col].copy()
        converted = pd.to_numeric(original, errors="coerce")
        invalid = original.notna() & converted.isna()
        for idx in invalid.to_numpy().nonzero()[0]:
            errors.append(f"Row {idx + 2}: '{col}' must contain a numeric value or be blank if optional.")
        df[col] = converted

        if col in REQUIRED_COLUMNS:
            pass
        non_negative = converted.notna() & (converted < 0)
        for idx in non_negative.to_numpy().nonzero()[0]:
            errors.append(f"Row {idx + 2}: '{col}' cannot be negative.")

    for col in ["activity_count", "doctors_fte", "nurses_fte"]:
        for idx in df[col].isna().to_numpy().nonzero()[0]:
            errors.append(f"Row {idx + 2}: '{col}' is required and must be numeric.")

    burnout_bad = df["burnout_index"].notna() & ~df["burnout_index"].between(0, 100)
    for idx in burnout_bad.to_numpy().nonzero()[0]:
        errors.append(f"Row {idx + 2}: 'burnout_index' must be between 0 and 100.")

    ed_bad = (
        df["ed_attendances"].notna()
        & df["ed_within_4h_count"].notna()
        & (df["ed_within_4h_count"] > df["ed_attendances"])
    )
    for idx in ed_bad.to_numpy().nonzero()[0]:
        errors.append(f"Row {idx + 2}: 'ed_within_4h_count' cannot exceed 'ed_attendances'.")

    bed_bad = (
        df["staffed_beds"].notna()
        & df["occupied_beds"].notna()
        & (df["occupied_beds"] > df["staffed_beds"])
    )
    for idx in bed_bad.to_numpy().nonzero()[0]:
        errors.append(f"Row {idx + 2}: 'occupied_beds' cannot exceed 'staffed_beds'.")

    icu_bad = (
        df["icu_beds_available"].notna()
        & df["icu_beds_occupied"].notna()
        & (df["icu_beds_occupied"] > df["icu_beds_available"])
    )
    for idx in icu_bad.to_numpy().nonzero()[0]:
        errors.append(f"Row {idx + 2}: 'icu_beds_occupied' cannot exceed 'icu_beds_available'.")

    duplicate_key = df.duplicated(["facility_name", "unit_name", "reporting_period"], keep=False)
    if duplicate_key.any():
        dup_rows = (duplicate_key.to_numpy().nonzero()[0] + 2).tolist()
        errors.append("Duplicate facility/unit/reporting_period records at CSV row(s): " + ", ".join(map(str, dup_rows)))

    if errors:
        return None, errors, warnings

    df["reporting_period_date"] = pd.to_datetime(df["reporting_period"] + "-01", format="%Y-%m-%d")
    df["clinical_staff_fte"] = df["doctors_fte"].fillna(0) + df["nurses_fte"].fillna(0)
    df["activity_per_clinical_fte"] = np.where(
        df["clinical_staff_fte"] > 0,
        df["activity_count"] / df["clinical_staff_fte"],
        np.nan,
    )
    df["doctor_gap_fte"] = df["required_doctors_fte"] - df["doctors_fte"]
    df["nurse_gap_fte"] = df["required_nurses_fte"] - df["nurses_fte"]
    df["staffing_gap_total_fte"] = df[["doctor_gap_fte", "nurse_gap_fte"]].clip(lower=0).sum(axis=1, min_count=1)
    df["bed_occupancy_pct"] = np.where(
        df["staffed_beds"] > 0,
        (df["occupied_beds"] / df["staffed_beds"]) * 100,
        np.nan,
    )
    df["icu_occupancy_pct"] = np.where(
        df["icu_beds_available"] > 0,
        (df["icu_beds_occupied"] / df["icu_beds_available"]) * 100,
        np.nan,
    )
    df["ed_within_4h_pct"] = np.where(
        df["ed_attendances"] > 0,
        (df["ed_within_4h_count"] / df["ed_attendances"]) * 100,
        np.nan,
    )

    return df.sort_values(["reporting_period_date", "facility_name", "unit_type", "unit_name"]).reset_index(drop=True), errors, warnings


def generate_upload_recommendations(df: pd.DataFrame) -> list[dict]:
    """Generate descriptive, unit-level options from a validated uploaded dataset."""
    if df is None or df.empty:
        return []

    latest_period = df["reporting_period_date"].max()
    latest = df[df["reporting_period_date"] == latest_period].copy()
    recs: list[dict] = []

    # Direct staffing-gap rules are only applied when local required-FTE fields exist.
    staff_rows = latest[
        latest["required_doctors_fte"].notna() | latest["required_nurses_fte"].notna()
    ].copy()
    if not staff_rows.empty:
        for _, row in staff_rows.iterrows():
            shortfalls = []
            if pd.notna(row["doctor_gap_fte"]) and row["doctor_gap_fte"] > 0:
                shortfalls.append(f"doctor gap {row['doctor_gap_fte']:.1f} FTE")
            if pd.notna(row["nurse_gap_fte"]) and row["nurse_gap_fte"] > 0:
                shortfalls.append(f"nurse gap {row['nurse_gap_fte']:.1f} FTE")
            if not shortfalls:
                continue

            same_org_surplus = []
            for role, actual_col, required_col, gap_col in [
                ("doctor", "doctors_fte", "required_doctors_fte", "doctor_gap_fte"),
                ("nurse", "nurses_fte", "required_nurses_fte", "nurse_gap_fte"),
            ]:
                if pd.notna(row[gap_col]) and row[gap_col] > 0:
                    candidates = latest[
                        (latest["unit_type"] == row["unit_type"])
                        & latest[required_col].notna()
                        & (latest[actual_col] > latest[required_col])
                        & ~((latest["facility_name"] == row["facility_name"]) & (latest["unit_name"] == row["unit_name"]))
                    ]
                    for _, donor in candidates.iterrows():
                        available = float(donor[actual_col] - donor[required_col])
                        same_org_surplus.append(f"{donor['facility_name']} / {donor['unit_name']}: {role} headroom {available:.1f} FTE above the supplied requirement")

            options = []
            if same_org_surplus:
                options.append({
                    "name": "Assess safe staff redistribution",
                    "action": "Review whether appropriately qualified staff from units with reported staffing above their stated requirement could support the identified gap.",
                    "trade_off": "This is only a potential review opportunity. Confirm skill mix, demand, rosters, contracts and safe staffing in both receiving and donor units before any move.",
                    "candidates": same_org_surplus[:4],
                })
            options.append({
                "name": "Review recruitment or temporary cover",
                "action": "If the gap is persistent and cannot be safely covered through existing capacity, assess targeted recruitment, bank/agency cover or cross-training.",
                "trade_off": "Recruitment and temporary cover carry financial costs and may have lead times; temporary cover may not provide continuity.",
                "candidates": [],
            })
            options.append({
                "name": "Validate workload and establishment assumptions",
                "action": "Confirm that the required FTE values reflect current activity, case complexity, opening hours and local staffing policy.",
                "trade_off": "Staffing requirements may need clinical and operational review; activity counts alone do not capture complexity.",
                "candidates": [],
            })
            recs.append({
                "title": f"Review staffing gap: {row['unit_name']} ({row['facility_name']})",
                "priority": "High" if sum(float(row[x]) for x in ["doctor_gap_fte", "nurse_gap_fte"] if pd.notna(row[x]) and row[x] > 0) >= 2 else "Moderate",
                "signals": ["Supplied establishment comparison: " + "; ".join(shortfalls) + "."],
                "interpretation": "Actual FTE is below the organisation-supplied required FTE for this unit. This is a data-defined gap, not an independently validated safe-staffing assessment.",
                "options": options,
                "additional_data": "Confirm grade/specialty mix, shift rosters, overtime, leave, patient acuity, skill requirements and locally approved establishment.",
            })

    # Workload comparisons are made only within a unit_type and latest period.
    activity_groups = latest.groupby("unit_type")
    for unit_type, group in activity_groups:
        if len(group) < 4 or group["activity_per_clinical_fte"].notna().sum() < 4:
            continue
        q75 = group["activity_per_clinical_fte"].quantile(0.75)
        q25 = group["activity_per_clinical_fte"].quantile(0.25)
        high = group[group["activity_per_clinical_fte"] >= q75]
        low = group[group["activity_per_clinical_fte"] <= q25]
        for _, row in high.iterrows():
            recs.append({
                "title": f"Review relative workload: {row['unit_name']} ({row['facility_name']})",
                "priority": "Moderate",
                "signals": [f"Activity per clinical FTE is {row['activity_per_clinical_fte']:.1f}, at or above the within-file upper quartile for {unit_type} units ({q75:.1f})."],
                "interpretation": "This is a relative workload proxy within the same unit type in the uploaded file. It does not account for acuity, complexity, service hours or staff skill mix.",
                "options": [
                    {"name": "Review workload distribution", "action": "Compare activity, acuity, opening hours, skill mix and staffing schedules across comparable units before considering changes.", "trade_off": "Raw activity per FTE may be misleading when case mix or service models differ."},
                    {"name": "Consider targeted operational support", "action": "Where local review confirms sustained pressure, assess temporary cover, roster adjustment or process improvement.", "trade_off": "Additional cover has cost and may shift pressure to other units."},
                ],
                "additional_data": "Case mix/acuity, operating hours, staff grades, overtime and time-stamped workload.",
            })
        # A lower proxy alone is not labelled surplus; it triggers a careful review only.
        for _, row in low.iterrows():
            if any(r["title"].endswith(f"{row['unit_name']} ({row['facility_name']})") for r in recs):
                continue
            recs.append({
                "title": f"Check capacity alignment: {row['unit_name']} ({row['facility_name']})",
                "priority": "Monitor",
                "signals": [f"Activity per clinical FTE is {row['activity_per_clinical_fte']:.1f}, at or below the within-file lower quartile for {unit_type} units ({q25:.1f})."],
                "interpretation": "Lower activity per FTE is not proof of overstaffing. It may reflect lower demand, more complex care, longer operating hours or incomplete activity recording.",
                "options": [
                    {"name": "Validate workload and staffing context", "action": "Check demand, acuity, staffing requirements and service hours before considering whether capacity could support another unit.", "trade_off": "Redistribution based on an unadjusted activity ratio could create unsafe staffing or reduce service access."}
                ],
                "additional_data": "Case mix/acuity, patient demand, staff grade/skill mix, operating hours and required establishment.",
            })

    # Relative signals for optional operational metrics.
    for metric, label, direction, explanation, options in [
        ("ed_within_4h_pct", "ED four-hour performance", "low", "ED performance is in the lower quartile of uploaded observations for the latest period.", [
            {"name": "Map ED flow bottlenecks", "action": "Review timestamped arrival, triage, diagnostics, decision and discharge/admission intervals.", "trade_off": "The metric alone does not establish the cause of delay."}
        ]),
        ("elective_wait_weeks", "Elective waiting time", "high", "Elective waiting time is in the upper quartile of uploaded observations for the latest period.", [
            {"name": "Review waiting-list and session capacity", "action": "Validate waiting-list status, urgency, session utilisation and cancellations.", "trade_off": "Additional sessions may require staffing, equipment and funding."}
        ]),
        ("icu_occupancy_pct", "ICU occupancy", "high", "ICU occupancy is in the upper quartile of uploaded observations for the latest period.", [
            {"name": "Validate staffed critical-care capacity", "action": "Compare physical beds with staffed/equipped beds and review step-down pathways.", "trade_off": "Occupancy must be interpreted alongside acuity, staffing and local escalation policy."}
        ]),
        ("burnout_index", "Burnout index", "high", "Burnout index is in the upper quartile of uploaded observations for the latest period.", [
            {"name": "Review workload and staff support", "action": "Examine rota patterns, overtime, staff feedback and retention indicators.", "trade_off": "A single index does not identify causes or which staff groups need support."}
        ]),
    ]:
        if metric not in latest.columns or latest[metric].notna().sum() < 4:
            continue
        threshold = latest[metric].quantile(0.25 if direction == "low" else 0.75)
        flagged = latest[latest[metric] <= threshold] if direction == "low" else latest[latest[metric] >= threshold]
        for _, row in flagged.iterrows():
            if metric == "burnout_index" and not 0 <= row[metric] <= 100:
                continue
            recs.append({
                "title": f"{label}: {row['unit_name']} ({row['facility_name']})",
                "priority": "Moderate",
                "signals": [f"{label}: {row[metric]:.1f}; within-file reference quartile: {threshold:.1f}."],
                "interpretation": explanation + " This is a within-file comparison, not a validated operational threshold.",
                "options": options,
                "additional_data": "Confirm metric definitions, data completeness, local standards and relevant patient/staff context.",
            })

    if not recs:
        recs.append({
            "title": "No rule-based pressure pattern flagged in the latest upload period",
            "priority": "Monitor",
            "signals": ["The current upload did not contain enough evidence to trigger the prototype's recommendation rules."],
            "interpretation": "This is not evidence that staffing or capacity is adequate. Required-FTE values and operational indicators may be incomplete.",
            "options": [{
                "name": "Review data completeness and local indicators",
                "action": "Confirm that required establishment, workload, service and staffing information is included and reviewed against local policy.",
                "trade_off": "Comparisons are limited where reporting definitions differ or there are too few comparable units."
            }],
            "additional_data": "Required staffing establishment, unit-level activity, demand, skill mix and relevant operational indicators."
        })

    return recs
