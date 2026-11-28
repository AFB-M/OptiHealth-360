import pandas as pd
import numpy as np


PERFORMANCE_METRICS = [
    "beds_per_1000",
    "icu_occupancy_pct",
    "ed_4hr_pct",
    "elective_wait_weeks",
    "excess_mortality_per_100k",
    "mortality_per_1000",
    "readmission_30d_pct",
    "avg_length_of_stay_days",
    "cardiovascular_prevalence_pct",
    "diabetes_prevalence_pct",
    "cancer_incidence_per_100k",
    "respiratory_illness_pct",
    "health_spend_per_capita_usd",
]

WORKFORCE_METRICS = [
    "doctors_per_1000",
    "nurses_per_1000",
    "vacancy_rate_pct",
    "burnout_index",
    "international_recruit_pct",
]


def build_regional_annual(
    performance_eda,
    workforce_eda
):

    keys = ["system_id", "country_id", "year"]

    # -----------------------------------------
    # 1. Validate quarterly coverage
    # -----------------------------------------

    quarter_counts = (
        performance_eda
        .groupby(keys)["date_id"]
        .nunique()
    )

    if not (quarter_counts == 4).all():
        raise ValueError(
            "Some region-year groups do not have "
            "exactly four quarterly observations."
        )

    # -----------------------------------------
    # 2. Annualize quarterly performance
    # -----------------------------------------

    regional_performance = (
        performance_eda
        .groupby(keys, as_index=False)
        .agg({
            **{
                metric: "mean"
                for metric in PERFORMANCE_METRICS
            },
            "population_thousands": "first",
            "country_name": "first",
        })
    )

    # -----------------------------------------
    # 3. Prepare annual workforce records
    # -----------------------------------------

    regional_workforce = workforce_eda[
        [
            "system_id",
            "country_id",
            "survey_year",
            *WORKFORCE_METRICS,
        ]
    ].copy()

    regional_workforce = regional_workforce.rename(
        columns={"survey_year": "year"}
    )

    if regional_workforce.duplicated(keys).any():
        raise ValueError(
            "Duplicate regional workforce year records found."
        )

    # -----------------------------------------
    # 4. Integrate annual performance
    #    with annual workforce
    # -----------------------------------------

    regional_annual = regional_performance.merge(
        regional_workforce,
        on=keys,
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    unmatched = (
        regional_annual["_merge"] != "both"
    ).sum()

    if unmatched > 0:
        raise ValueError(
            f"{unmatched} regional-year records "
            "have no matching workforce data."
        )

    regional_annual = regional_annual.drop(
        columns="_merge"
    )

    # -----------------------------------------
    # 5. Final validation
    # -----------------------------------------

    expected_rows = 212 * 7

    if len(regional_annual) != expected_rows:
        raise ValueError(
            f"Expected {expected_rows} rows, "
            f"found {len(regional_annual)}."
        )

    if regional_annual.duplicated(keys).any():
        raise ValueError(
            "Duplicate regional-year records found."
        )

    if regional_annual.isnull().any().any():
        raise ValueError(
            "Missing values found in regional annual dataset."
        )

    return regional_annual

def population_weighted_aggregate(
    df,
    group_columns,
    metric_columns,
    metadata_columns=None,
    weight_column="population_thousands"
):
    """
    Calculate population-weighted averages
    for grouped regional observations.
    """

    metadata_columns = metadata_columns or []

    rows = []

    for keys, group in df.groupby(
        group_columns,
        sort=True,
        dropna=False
    ):

        if not isinstance(keys, tuple):
            keys = (keys,)

        weights = pd.to_numeric(
            group[weight_column],
            errors="coerce"
        )

        if weights.isna().any() or (weights <= 0).any():
            raise ValueError(
                "Invalid population weights detected."
            )

        row = dict(zip(group_columns, keys))

        # Preserve metadata
        for column in metadata_columns:

            unique_values = group[column].drop_duplicates()

            if len(unique_values) != 1:
                raise ValueError(
                    f"Inconsistent {column} within group."
                )

            row[column] = unique_values.iloc[0]

        # Calculate weighted averages
        for column in metric_columns:

            values = pd.to_numeric(
                group[column],
                errors="coerce"
            )

            if values.isna().any():
                raise ValueError(
                    f"Missing numeric values in {column}."
                )

            row[column] = np.average(
                values,
                weights=weights
            )

        rows.append(row)

    return pd.DataFrame(rows)


def build_country_aggregates(
    regional_annual,
    performance_eda,
    country_dimension
):

    # -----------------------------------------
    # 1. COUNTRY-YEAR DATASET
    # -----------------------------------------

    country_year = population_weighted_aggregate(
        df=regional_annual,
        group_columns=["country_id", "year"],
        metric_columns=(
            PERFORMANCE_METRICS + WORKFORCE_METRICS
        )
    )

    country_metadata = country_dimension[
        [
            "country_id",
            "iso3",
            "country_name",
            "who_region",
            "income_group"
        ]
    ].copy()

    country_year = country_year.merge(
        country_metadata,
        on="country_id",
        how="left",
        validate="many_to_one"
    )

    country_year = country_year[
        [
            "country_id",
            "iso3",
            "country_name",
            "who_region",
            "income_group",
            "year",
            *PERFORMANCE_METRICS,
            *WORKFORCE_METRICS
        ]
    ]

    # -----------------------------------------
    # 2. COUNTRY-QUARTER DATASET
    # -----------------------------------------

    country_quarter = population_weighted_aggregate(
        df=performance_eda,
        group_columns=["country_id", "date_id"],
        metric_columns=PERFORMANCE_METRICS,
        metadata_columns=[
            "iso3",
            "country_name",
            "who_region",
            "income_group",
            "year",
            "quarter",
            "year_quarter",
            "uk_fiscal_year",
            "pandemic_phase",
            "is_acute_pandemic"
        ]
    )

    country_quarter = country_quarter[
        [
            "country_id",
            "iso3",
            "country_name",
            "who_region",
            "income_group",
            "date_id",
            "year",
            "quarter",
            "year_quarter",
            "uk_fiscal_year",
            "pandemic_phase",
            "is_acute_pandemic",
            *PERFORMANCE_METRICS
        ]
    ]

    # -----------------------------------------
    # 3. VALIDATION
    # -----------------------------------------

    if country_year.shape != (224, 24):
        raise ValueError(
            f"Unexpected country-year dimensions: "
            f"{country_year.shape}"
        )

    if country_quarter.shape != (896, 25):
        raise ValueError(
            f"Unexpected country-quarter dimensions: "
            f"{country_quarter.shape}"
        )

    if country_year.duplicated(
        ["country_id", "year"]
    ).any():
        raise ValueError(
            "Duplicate country-year records found."
        )

    if country_quarter.duplicated(
        ["country_id", "date_id"]
    ).any():
        raise ValueError(
            "Duplicate country-quarter records found."
        )

    if not (
        country_year.groupby("country_id")["year"]
        .nunique() == 7
    ).all():
        raise ValueError(
            "Country-year coverage is incomplete."
        )

    if not (
        country_quarter.groupby("country_id")["date_id"]
        .nunique() == 28
    ).all():
        raise ValueError(
            "Country-quarter coverage is incomplete."
        )

    if country_year.isnull().any().any():
        raise ValueError(
            "Missing values in country-year dataset."
        )

    if country_quarter.isnull().any().any():
        raise ValueError(
            "Missing values in country-quarter dataset."
        )

    return {
        "country_year": country_year,
        "country_quarter": country_quarter
    }

def build_global_quarter(performance_eda):

    # Aggregate regional performance by quarter
    global_quarter = population_weighted_aggregate(
        df=performance_eda,
        group_columns=["date_id"],
        metric_columns=PERFORMANCE_METRICS,
        metadata_columns=[
            "year",
            "quarter",
            "year_quarter",
            "pandemic_phase"
        ]
    )

    # Arrange columns
    global_quarter = global_quarter[
        [
            "date_id",
            "year",
            "quarter",
            "year_quarter",
            "pandemic_phase",
            *PERFORMANCE_METRICS
        ]
    ]

    global_quarter = (
        global_quarter
        .sort_values("date_id")
        .reset_index(drop=True)
    )

    # Validation
    if global_quarter.shape != (28, 18):
        raise ValueError(
            f"Unexpected global dataset dimensions: "
            f"{global_quarter.shape}"
        )

    if global_quarter["date_id"].duplicated().any():
        raise ValueError(
            "Duplicate quarterly records detected."
        )

    if global_quarter.isnull().any().any():
        raise ValueError(
            "Missing values detected in global quarterly dataset."
        )

    return global_quarter


def build_resilience_analytics(country_quarter):

    metadata = [
        "country_id",
        "iso3",
        "country_name",
        "who_region",
        "income_group"
    ]

    resilience_metrics = [
        "icu_occupancy_pct",
        "ed_4hr_pct",
        "elective_wait_weeks",
        "excess_mortality_per_100k"
    ]

    phase_names = {
        "Pre-Pandemic": "pre_pandemic",
        "Acute Pandemic": "acute_pandemic",
        "Recovery": "recovery",
        "Post-Pandemic": "post_pandemic"
    }

    # -----------------------------------------
    # 1. Calculate country averages per phase
    # -----------------------------------------

    country_phase = (
        country_quarter
        .groupby(
            metadata + ["pandemic_phase"],
            as_index=False
        )[resilience_metrics]
        .mean()
    )

    # -----------------------------------------
    # 2. Reshape phase averages into wide format
    # -----------------------------------------

    pivoted = country_phase.pivot(
        index="country_id",
        columns="pandemic_phase",
        values=resilience_metrics
    )

    country_resilience = (
        country_quarter[metadata]
        .drop_duplicates("country_id")
        .set_index("country_id")
    )

    for metric in resilience_metrics:

        for phase, phase_slug in phase_names.items():

            if (metric, phase) not in pivoted.columns:
                raise ValueError(
                    f"Missing phase data: {metric}, {phase}"
                )

            country_resilience[
                f"{metric}__{phase_slug}"
            ] = pivoted[(metric, phase)].reindex(
                country_resilience.index
            )

    country_resilience = country_resilience.reset_index()

    # -----------------------------------------
    # 3. Calculate changes relative to baseline
    # -----------------------------------------

    comparison_phases = [
        "acute_pandemic",
        "recovery",
        "post_pandemic"
    ]

    for metric in resilience_metrics:

        for phase in comparison_phases:

            country_resilience[
                f"{metric}__{phase}_minus_pre"
            ] = (
                country_resilience[
                    f"{metric}__{phase}"
                ]
                -
                country_resilience[
                    f"{metric}__pre_pandemic"
                ]
            )

    # -----------------------------------------
    # 4. Create acute shock indicators
    # -----------------------------------------

    country_resilience["icu_shock"] = (
        country_resilience[
            "icu_occupancy_pct__acute_pandemic_minus_pre"
        ]
    )

    country_resilience["ed_shock"] = -(
        country_resilience[
            "ed_4hr_pct__acute_pandemic_minus_pre"
        ]
    )

    country_resilience["waiting_shock"] = (
        country_resilience[
            "elective_wait_weeks__acute_pandemic_minus_pre"
        ]
    )

    country_resilience["mortality_shock"] = (
        country_resilience[
            "excess_mortality_per_100k__acute_pandemic_minus_pre"
        ]
    )

    # -----------------------------------------
    # 5. Create residual deterioration indicators
    # -----------------------------------------

    country_resilience["icu_residual"] = (
        country_resilience[
            "icu_occupancy_pct__post_pandemic_minus_pre"
        ]
    )

    country_resilience["ed_residual"] = -(
        country_resilience[
            "ed_4hr_pct__post_pandemic_minus_pre"
        ]
    )

    country_resilience["waiting_residual"] = (
        country_resilience[
            "elective_wait_weeks__post_pandemic_minus_pre"
        ]
    )

    country_resilience["mortality_residual"] = (
        country_resilience[
            "excess_mortality_per_100k__post_pandemic_minus_pre"
        ]
    )

    # -----------------------------------------
    # 6. Standardize the indicators
    # -----------------------------------------

    shock_columns = [
        "icu_shock",
        "ed_shock",
        "waiting_shock",
        "mortality_shock"
    ]

    residual_columns = [
        "icu_residual",
        "ed_residual",
        "waiting_residual",
        "mortality_residual"
    ]

    for column in shock_columns + residual_columns:

        standard_deviation = country_resilience[
            column
        ].std(ddof=0)

        if standard_deviation == 0:
            country_resilience[f"{column}_z"] = 0.0

        else:
            country_resilience[
                f"{column}_z"
            ] = (
                country_resilience[column]
                - country_resilience[column].mean()
            ) / standard_deviation

    # -----------------------------------------
    # 7. Calculate composite indices
    # -----------------------------------------

    shock_z = [
        f"{column}_z"
        for column in shock_columns
    ]

    residual_z = [
        f"{column}_z"
        for column in residual_columns
    ]

    country_resilience[
        "pandemic_shock_burden_index"
    ] = country_resilience[shock_z].mean(axis=1)

    country_resilience[
        "post_pandemic_residual_burden_index"
    ] = country_resilience[residual_z].mean(axis=1)

    # -----------------------------------------
    # 8. Validate
    # -----------------------------------------

    if len(country_resilience) != 32:
        raise ValueError(
            "Expected 32 countries in resilience dataset."
        )

    if country_resilience.isnull().any().any():
        raise ValueError(
            "Missing values found in resilience dataset."
        )

    if country_resilience["country_id"].duplicated().any():
        raise ValueError(
            "Duplicate countries found in resilience dataset."
        )

    return {
        "country_phase": country_phase,
        "country_resilience": country_resilience,
    }