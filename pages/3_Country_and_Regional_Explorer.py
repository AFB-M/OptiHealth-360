
import streamlit as st
import pandas as pd
import plotly.express as px

from src.data_service import get_processed_data
from src.chart_theme import (
    configure_plotly_theme,
    install_plotly_chart_styling
)

configure_plotly_theme()
install_plotly_chart_styling(st)

# ==========================================
# PAGE HEADER
# ==========================================

st.title("Country and Regional Explorer")

st.markdown(
    """
    Compare health-system indicators across countries,
    examine historical performance and explore regional
    differences within individual countries.
    """
)

st.caption(
    "Exploratory benchmarking using synthetic "
    "country- and regional-level data, 2018–2024."
)


# ==========================================
# LOAD DATA
# ==========================================

try:

    app_data = get_processed_data()

    country_year = app_data["country_year"]

    regional_annual = app_data["regional_annual"]

    source = app_data["source"]

    health_system = source["health_system"]

except Exception as error:

    st.error(
        f"Unable to load analytical data: {error}"
    )

    st.stop()


# ==========================================
# CHART FORMATTING
# ==========================================

def style_chart(fig, height=450):

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color="#263238"),
        height=height,
        margin=dict(
            l=20,
            r=25,
            t=60,
            b=55
        )
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#E5E7EB"
    )

    fig.update_yaxes(
        showgrid=False
    )

    return fig


# ==========================================
# INDICATOR DEFINITIONS
# ==========================================

INDICATORS = {

    "ED 4-Hour Performance": {
        "column": "ed_4hr_pct",
        "unit": "%",
        "direction": "higher",
        "description": (
            "Higher values indicate a greater proportion "
            "of patients seen within four hours."
        )
    },

    "Elective Waiting Time": {
        "column": "elective_wait_weeks",
        "unit": "weeks",
        "direction": "lower",
        "description": (
            "Lower values indicate shorter recorded "
            "elective waiting times."
        )
    },

    "Doctors per 1,000": {
        "column": "doctors_per_1000",
        "unit": "per 1,000",
        "direction": "higher",
        "description": (
            "Describes the relative availability of doctors."
        )
    },

    "Nurses per 1,000": {
        "column": "nurses_per_1000",
        "unit": "per 1,000",
        "direction": "higher",
        "description": (
            "Describes the relative availability of nurses."
        )
    },

    "Workforce Vacancy Rate": {
        "column": "vacancy_rate_pct",
        "unit": "%",
        "direction": "lower",
        "description": (
            "A lower recorded vacancy rate indicates "
            "fewer unfilled workforce positions."
        )
    },

    "Burnout Index": {
        "column": "burnout_index",
        "unit": "index",
        "direction": "lower",
        "description": (
            "A lower index indicates a lower recorded "
            "burnout level in this dataset."
        )
    },

    "Hospital Beds per 1,000": {
        "column": "beds_per_1000",
        "unit": "per 1,000",
        "direction": "context",
        "description": (
            "Provides context about bed availability. "
            "A higher value is not automatically evidence "
            "of greater efficiency or better care."
        )
    },

    "ICU Occupancy": {
        "column": "icu_occupancy_pct",
        "unit": "%",
        "direction": "context",
        "description": (
            "Reflects ICU utilization. Neither higher "
            "nor lower occupancy is automatically better."
        )
    },

    "Health Spending per Capita": {
        "column": "health_spend_per_capita_usd",
        "unit": "USD",
        "direction": "context",
        "description": (
            "Provides financial context and should not "
            "be interpreted as a direct efficiency score."
        )
    },

    "Excess Mortality": {
        "column": "excess_mortality_per_100k",
        "unit": "per 100,000",
        "direction": "lower",
        "description": (
            "Lower values represent lower recorded "
            "excess mortality in the dataset."
        )
    }
}


def format_value(value, unit):

    if unit == "%":
        return f"{value:.1f}%"

    if unit == "weeks":
        return f"{value:.2f} weeks"

    if unit == "per 1,000":
        return f"{value:.2f} per 1,000"

    if unit == "USD":
        return f"${value:,.0f}"

    if unit == "per 100,000":
        return f"{value:.2f} per 100,000"

    return f"{value:.2f}"


# ==========================================
# PREPARE REGIONAL METADATA
# ==========================================

region_metadata = health_system[
    [
        "system_id",
        "system_name",
        "area_type",
        "hospitals_count"
    ]
].drop_duplicates()

regional_data = regional_annual.merge(
    region_metadata,
    on="system_id",
    how="left",
    validate="many_to_one"
)

if regional_data["system_name"].isna().any():

    st.error(
        "Some regional records could not be matched "
        "to their metadata."
    )

    st.stop()


# ==========================================
# PAGE NAVIGATION
# ==========================================

st.divider()

benchmark_tab, trend_tab, region_tab = st.tabs(
    [
        "Country Benchmarking",
        "Country Trends",
        "Regional Explorer"
    ]
)


# ==========================================
# TAB 1: COUNTRY BENCHMARKING
# ==========================================

with benchmark_tab:

    st.subheader("Country Performance Comparison")

    st.markdown(
        """
        Compare countries across selected indicators
        using annual population-weighted estimates.
        """
    )

    available_years = sorted(
        country_year["year"].unique()
    )

    selected_year = st.selectbox(
        "Select comparison year",
        available_years,
        index=len(available_years) - 1,
        key="benchmark_year"
    )

    selected_indicator = st.selectbox(
        "Select indicator",
        list(INDICATORS.keys()),
        key="benchmark_indicator"
    )

    config = INDICATORS[selected_indicator]

    metric = config["column"]

    direction = config["direction"]

    benchmark = country_year[
        country_year["year"] == selected_year
    ].copy()

    benchmark = benchmark.dropna(
        subset=[metric]
    )

    if benchmark.empty:

        st.warning(
            "No country observations are available."
        )

    else:

        # --------------------------------------
        # COUNTRY SELECTION
        # --------------------------------------

        country_options = sorted(
            benchmark["country_name"].unique()
        )

        default_country = (
            "Nigeria"
            if "Nigeria" in country_options
            else country_options[0]
        )

        selected_country = st.selectbox(
            "Highlight a country",
            country_options,
            index=country_options.index(default_country),
            key="highlight_country"
        )

        selected_value = benchmark.loc[
            benchmark["country_name"] == selected_country,
            metric
        ].iloc[0]

        median_value = benchmark[metric].median()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Selected Country",
            format_value(selected_value, config["unit"])
        )

        col2.metric(
            "Sample Median",
            format_value(median_value, config["unit"])
        )

        col3.metric(
            "Countries Compared",
            len(benchmark)
        )

        st.caption(config["description"])

        # --------------------------------------
        # SORT COUNTRIES
        # --------------------------------------

        if direction == "higher":

            chart_data = benchmark.sort_values(
                metric,
                ascending=False
            )

            interpretation = (
                "Higher values appear toward the top. "
                "This is a relative comparison, not a clinical ranking."
            )

        elif direction == "lower":

            chart_data = benchmark.sort_values(
                metric,
                ascending=True
            )

            interpretation = (
                "Lower values appear toward the top. "
                "This is a relative comparison, not a clinical ranking."
            )

        else:

            chart_data = benchmark.sort_values(
                metric,
                ascending=False
            )

            interpretation = (
                "Countries are sorted by numeric value only. "
                "This indicator is contextual and is not used "
                "to designate the best-performing country."
            )

        st.info(interpretation)

        # --------------------------------------
        # COUNTRY COMPARISON CHART
        # --------------------------------------

        fig = px.bar(
            chart_data,
            x=metric,
            y="country_name",
            orientation="h",
            hover_name="country_name",
            labels={
                metric: selected_indicator,
                "country_name": "Country"
            },
            title=(
                f"{selected_indicator} — {selected_year}"
            )
        )

        fig.add_vline(
            x=median_value,
            line_dash="dash",
            annotation_text="Sample median",
            annotation_position="top"
        )

        fig.update_yaxes(
            categoryorder="array",
            categoryarray=chart_data[
                "country_name"
            ].tolist(),
            autorange="reversed"
        )

        style_chart(fig, height=750)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # --------------------------------------
        # COUNTRY TABLE
        # --------------------------------------

        with st.expander(
            "View country comparison table"
        ):

            table = benchmark[
                [
                    "country_name",
                    "who_region",
                    "income_group",
                    metric
                ]
            ].copy()

            table = table.sort_values(
                metric,
                ascending=direction == "lower"
            )

            table = table.rename(
                columns={
                    "country_name": "Country",
                    "who_region": "WHO Region",
                    "income_group": "Income Group",
                    metric: selected_indicator
                }
            )

            st.dataframe(
                table.round(3),
                use_container_width=True,
                hide_index=True
            )

        st.caption(
            "Country estimates are population-weighted "
            "aggregations of regional observations. "
            "They may not equal officially reported "
            "national statistics."
        )


# ==========================================
# TAB 2: COUNTRY TRENDS
# ==========================================

with trend_tab:

    st.subheader("Historical Country Trends")

    st.markdown(
        """
        Examine how a selected health-system indicator
        has changed across countries between 2018 and 2024.
        """
    )

    trend_indicator = st.selectbox(
        "Select indicator",
        list(INDICATORS.keys()),
        key="trend_indicator"
    )

    trend_config = INDICATORS[trend_indicator]

    trend_metric = trend_config["column"]

    all_countries = sorted(
        country_year["country_name"].unique()
    )

    default_countries = [
        country
        for country in [
            "Nigeria",
            "United Kingdom",
            "United States",
            "South Africa"
        ]
        if country in all_countries
    ]

    selected_countries = st.multiselect(
        "Select countries to compare",
        all_countries,
        default=default_countries
    )

    st.caption(trend_config["description"])

    if not selected_countries:

        st.info(
            "Select at least one country to display its trend."
        )

    else:

        trend_data = country_year[
            country_year["country_name"].isin(
                selected_countries
            )
        ].copy()

        trend_fig = px.line(
            trend_data,
            x="year",
            y=trend_metric,
            color="country_name",
            markers=True,
            labels={
                "year": "Year",
                trend_metric: trend_indicator,
                "country_name": "Country"
            },
            title=f"{trend_indicator}: 2018–2024"
        )

        style_chart(trend_fig, height=500)

        st.plotly_chart(
            trend_fig,
            use_container_width=True
        )

        with st.expander(
            "View selected country trend data"
        ):

            st.dataframe(
                trend_data[
                    [
                        "country_name",
                        "year",
                        trend_metric
                    ]
                ].sort_values(
                    ["country_name", "year"]
                ).round(3),
                use_container_width=True,
                hide_index=True
            )


# ==========================================
# TAB 3: REGIONAL EXPLORER
# ==========================================

with region_tab:

    st.subheader("Within-Country Regional Comparison")

    st.markdown(
        """
        Explore how health-system indicators vary across
        regions belonging to the same country.
        """
    )

    # --------------------------------------
    # COUNTRY SELECTION
    # --------------------------------------

    regional_countries = sorted(
        regional_data["country_name"].dropna().unique()
    )

    default_region_country = (
        "Nigeria"
        if "Nigeria" in regional_countries
        else regional_countries[0]
    )

    selected_region_country = st.selectbox(
        "Select country",
        regional_countries,
        index=regional_countries.index(
            default_region_country
        ),
        key="regional_country"
    )

    # --------------------------------------
    # YEAR SELECTION
    # --------------------------------------

    regional_years = sorted(
        regional_data["year"].unique()
    )

    selected_regional_year = st.selectbox(
        "Select year",
        regional_years,
        index=len(regional_years) - 1,
        key="regional_year"
    )

    # --------------------------------------
    # INDICATOR SELECTION
    # --------------------------------------

    regional_indicator = st.selectbox(
        "Select regional indicator",
        list(INDICATORS.keys()),
        key="regional_indicator"
    )

    regional_config = INDICATORS[regional_indicator]

    regional_metric = regional_config["column"]

    # --------------------------------------
    # FILTER REGIONS
    # --------------------------------------

    region_comparison = regional_data[
        (
            regional_data["country_name"]
            == selected_region_country
        )
        &
        (
            regional_data["year"]
            == selected_regional_year
        )
    ].copy()

    region_comparison = region_comparison.dropna(
        subset=[regional_metric]
    )

    if region_comparison.empty:

        st.warning(
            "No regional observations are available "
            "for this selection."
        )

    else:

        region_comparison["region_label"] = (
            region_comparison["system_name"].astype(str)
            + " | "
            + region_comparison["area_type"].astype(str)
            + " | ID "
            + region_comparison["system_id"].astype(str)
        )

        regional_median = (
            region_comparison[regional_metric].median()
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Regions Compared",
            len(region_comparison)
        )

        col2.metric(
            "Country Regional Median",
            format_value(
                regional_median,
                regional_config["unit"]
            )
        )

        col3.metric(
            "Observation Year",
            selected_regional_year
        )

        st.caption(regional_config["description"])

        # ----------------------------------
        # ORDER REGIONS
        # ----------------------------------

        if regional_config["direction"] == "higher":

            region_comparison = (
                region_comparison.sort_values(
                    regional_metric,
                    ascending=False
                )
            )

        else:

            region_comparison = (
                region_comparison.sort_values(
                    regional_metric,
                    ascending=True
                )
            )

        region_fig = px.bar(
            region_comparison,
            x=regional_metric,
            y="region_label",
            orientation="h",
            labels={
                regional_metric: regional_indicator,
                "region_label": "Health system / region"
            },
            title=(
                f"{regional_indicator} across regions "
                f"in {selected_region_country}"
            )
        )

        region_fig.add_vline(
            x=regional_median,
            line_dash="dash",
            annotation_text="Country regional median",
            annotation_position="top"
        )

        region_fig.update_yaxes(
            categoryorder="array",
            categoryarray=region_comparison[
                "region_label"
            ].tolist(),
            autorange="reversed"
        )

        style_chart(region_fig, height=500)

        st.plotly_chart(
            region_fig,
            use_container_width=True
        )

        # ----------------------------------
        # REGIONAL DATA TABLE
        # ----------------------------------

        with st.expander(
            "View regional comparison table"
        ):

            columns_to_show = [
                "system_name",
                "area_type",
                "population_thousands",
                regional_metric
            ]

            regional_table = region_comparison[
                columns_to_show
            ].rename(
                columns={
                    "system_name": "Region",
                    "area_type": "Area Type",
                    "population_thousands": "Population (thousands)",
                    regional_metric: regional_indicator
                }
            )

            st.dataframe(
                regional_table.round(3),
                use_container_width=True,
                hide_index=True
            )

        st.caption(
            "The regional median describes the selected "
            "country and year. It is a sample-relative "
            "benchmark, not a clinical or operational standard."
        )


# ==========================================
# DATA INTERPRETATION SAFEGUARD
# ==========================================

st.divider()

st.info(
    """
    OptiHealth 360 uses synthetic, aggregated data.
    Country estimates are population-weighted regional
    averages, while regional comparisons describe the
    selected regions within a country.

    Comparisons are exploratory. They do not establish
    causation, absolute health-system quality or clinical
    performance standards.
    """
)