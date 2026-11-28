import pandas as pd


def build_joined_tables(data):

    # Retrieve source datasets
    country = data["country"].copy()
    date = data["date"].copy()
    system = data["health_system"].copy()
    performance = data["health_performance"].copy()
    workforce = data["workforce"].copy()

    # ------------------------------------------------
    # 1. VALIDATE SOURCE KEYS
    # ------------------------------------------------

    if country["country_id"].duplicated().any():
        raise ValueError("Duplicate country IDs found.")

    if date["date_id"].duplicated().any():
        raise ValueError("Duplicate date IDs found.")

    if system["system_id"].duplicated().any():
        raise ValueError("Duplicate system IDs found.")

    if performance.duplicated(
        ["system_id", "date_id"]
    ).any():
        raise ValueError("Duplicate performance records found.")

    if workforce.duplicated(
        ["system_id", "survey_year"]
    ).any():
        raise ValueError("Duplicate workforce records found.")

    # ------------------------------------------------
    # 2. BUILD PERFORMANCE DATASET
    # ------------------------------------------------

    performance_eda = performance.merge(
        system,
        on=["system_id", "country_id"],
        how="left",
        validate="many_to_one",
        indicator="_system_match"
    )

    unmatched_performance_systems = (
        performance_eda["_system_match"] != "both"
    ).sum()

    performance_eda.drop(
        columns="_system_match",
        inplace=True
    )

    performance_eda = performance_eda.merge(
        country,
        on="country_id",
        how="left",
        validate="many_to_one"
    )

    performance_eda = performance_eda.merge(
        date,
        on="date_id",
        how="left",
        validate="many_to_one"
    )

    # ------------------------------------------------
    # 3. BUILD WORKFORCE DATASET
    # ------------------------------------------------

    workforce_eda = workforce.merge(
        system,
        on=["system_id", "country_id"],
        how="left",
        validate="many_to_one",
        indicator="_system_match"
    )

    unmatched_workforce_systems = (
        workforce_eda["_system_match"] != "both"
    ).sum()

    workforce_eda.drop(
        columns="_system_match",
        inplace=True
    )

    workforce_eda = workforce_eda.merge(
        country,
        on="country_id",
        how="left",
        validate="many_to_one"
    )

    workforce_eda = workforce_eda.merge(
        date,
        on="date_id",
        how="left",
        validate="many_to_one"
    )

    # ------------------------------------------------
    # 4. VALIDATE ROW COUNTS AND DATE CONSISTENCY
    # ------------------------------------------------

    if len(performance_eda) != len(performance):
        raise ValueError(
            "Performance row count changed after merging."
        )

    if len(workforce_eda) != len(workforce):
        raise ValueError(
            "Workforce row count changed after merging."
        )

    if unmatched_performance_systems > 0:
        raise ValueError(
            "Some performance records have unmatched systems."
        )

    if unmatched_workforce_systems > 0:
        raise ValueError(
            "Some workforce records have unmatched systems."
        )

    if performance_eda[
        ["country_name", "system_name", "year"]
    ].isnull().any().any():
        raise ValueError(
            "Missing metadata detected in performance dataset."
        )

    if workforce_eda[
        ["country_name", "system_name", "year"]
    ].isnull().any().any():
        raise ValueError(
            "Missing metadata detected in workforce dataset."
        )

    if not (
        workforce_eda["survey_year"]
        == workforce_eda["year"]
    ).all():
        raise ValueError(
            "Workforce survey years do not match date years."
        )

    # ------------------------------------------------
    # 5. CREATE JOIN AUDIT
    # ------------------------------------------------

    join_audit = pd.DataFrame([
        {
            "dataset": "Performance",
            "source_rows": len(performance),
            "joined_rows": len(performance_eda),
            "regions": performance_eda["system_id"].nunique(),
            "countries": performance_eda["country_id"].nunique(),
            "periods": performance_eda["date_id"].nunique(),
            "unmatched_systems": unmatched_performance_systems
        },
        {
            "dataset": "Workforce",
            "source_rows": len(workforce),
            "joined_rows": len(workforce_eda),
            "regions": workforce_eda["system_id"].nunique(),
            "countries": workforce_eda["country_id"].nunique(),
            "periods": workforce_eda["survey_year"].nunique(),
            "unmatched_systems": unmatched_workforce_systems
        }
    ])

    return {
        "performance_eda": performance_eda,
        "workforce_eda": workforce_eda,
        "join_audit": join_audit
    }