
import streamlit as st

from src.data_loader import load_datasets
from src.preprocessing import build_joined_tables

from src.analytics import (
    build_regional_annual,
    build_country_aggregates,
    build_global_quarter,
    build_resilience_analytics,
)


@st.cache_data(show_spinner="Preparing OptiHealth 360 analytics...")
def get_processed_data():

    # Load original datasets
    data, missing_files, load_errors = load_datasets()

    if missing_files or load_errors:
        raise RuntimeError(
            f"Missing files: {missing_files}. "
            f"Loading errors: {load_errors}"
        )

    # Integrate original datasets
    joined = build_joined_tables(data)

    performance_eda = joined["performance_eda"]
    workforce_eda = joined["workforce_eda"]

    # Annual regional dataset
    regional_annual = build_regional_annual(
        performance_eda,
        workforce_eda
    )

    # Country-level datasets
    country_data = build_country_aggregates(
        regional_annual,
        performance_eda,
        data["country"]
    )

    country_year = country_data["country_year"]
    country_quarter = country_data["country_quarter"]

    # Global quarterly dataset
    global_quarter = build_global_quarter(
        performance_eda
    )

    # Pandemic resilience analytics
    resilience_data = build_resilience_analytics(
        country_quarter
    )

    return {
        "source": data,
        "performance": performance_eda,
        "workforce": workforce_eda,
        "regional_annual": regional_annual,
        "country_year": country_year,
        "country_quarter": country_quarter,
        "global_quarter": global_quarter,
        "country_phase": resilience_data["country_phase"],
        "country_resilience": resilience_data["country_resilience"],
    }
