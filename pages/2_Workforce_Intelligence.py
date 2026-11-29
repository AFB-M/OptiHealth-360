
import streamlit as st
import pandas as pd
import plotly.express as px
from scipy.stats import spearmanr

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

st.title("Workforce Intelligence")

st.markdown(
    """
    Explore healthcare workforce availability, staffing
    patterns and their relationships with service-delivery
    performance.
    """
)

st.caption(
    "Historical workforce analysis using synthetic "
    "country- and regional-level data, 2018–2024."
)


# ==========================================
# CHART FORMATTING
# ==========================================

def style_chart(fig):

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color="#263238"),
        height=350,
        margin=dict(l=20, r=20, t=55, b=45)
    )

    fig.update_xaxes(
        showgrid=False
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#E5E7EB"
    )

    return fig


# ==========================================
# LOAD ANALYTICAL DATA
# ==========================================

try:

    app_data = get_processed_data()

    country_year = app_data["country_year"]

    regional_annual = app_data["regional_annual"]

    source = app_data["source"]

    health_system = source["health_system"]

except Exception as error:

    st.error(
        f"Unable to load workforce data: {error}"
    )

    st.stop()


# ==========================================
# PREPARE REGIONAL METADATA
# ==========================================

region_metadata = health_system[
    [
        "system_id",
        "country_id",
        "system_name",
        "area_type"
    ]
].drop_duplicates()

regional_data = regional_annual.merge(
    region_metadata,
    on=["system_id", "country_id"],
    how="left",
    validate="many_to_one"
)

if regional_data["system_name"].isna().any():

    st.error(
        "Some regional records could not be matched "
        "to their region names."
    )

    st.stop()


# ==========================================
# GEOGRAPHICAL SELECTION
# ==========================================

st.divider()

scope = st.radio(
    "Analysis level",
    ["Country", "Region"],
    horizontal=True
)

countries = sorted(
    country_year["country_name"].dropna().unique()
)

selected_country = st.selectbox(
    "Select country",
    countries
)


# ==========================================
# SELECT COUNTRY OR REGION
# ==========================================

if scope == "Country":

    df = country_year[
        country_year["country_name"] == selected_country
    ].copy()

    location_name = selected_country

else:

    regions = (
        regional_data[
            regional_data["country_name"] == selected_country
        ][
            ["system_id", "system_name", "area_type"]
        ]
        .drop_duplicates()
        .copy()
    )

    regions["region_label"] = (
        regions["system_name"].astype(str)
        + " | "
        + regions["area_type"].astype(str)
        + " | ID "
        + regions["system_id"].astype(str)
    )

    selected_region = st.selectbox(
        "Select health system / region",
        regions["region_label"].tolist()
    )

    selected_system_id = regions.loc[
        regions["region_label"] == selected_region,
        "system_id"
    ].iloc[0]

    df = regional_data[
        regional_data["system_id"] == selected_system_id
    ].copy()

    location_name = selected_region


df = (
    df.sort_values("year")
    .reset_index(drop=True)
)


if df.empty:

    st.warning(
        "No workforce observations are available "
        "for this selection."
    )

    st.stop()


# ==========================================
# LATEST WORKFORCE OBSERVATION
# ==========================================

latest = df.iloc[-1]

latest_year = int(latest["year"])


# ==========================================
# WORKFORCE OVERVIEW
# ==========================================

st.divider()

st.subheader(
    f"Workforce Overview — {location_name}"
)

st.caption(
    f"Latest available annual observation: {latest_year}"
)

col1, col2, col3, col4, col5 = st.columns(5)


col1.metric(
    "Doctors per 1,000",
    f"{latest['doctors_per_1000']:.2f}"
)

col2.metric(
    "Nurses per 1,000",
    f"{latest['nurses_per_1000']:.2f}"
)

col3.metric(
    "Vacancy Rate",
    f"{latest['vacancy_rate_pct']:.1f}%"
)

col4.metric(
    "Burnout Index",
    f"{latest['burnout_index']:.1f}"
)

col5.metric(
    "International Recruitment",
    f"{latest['international_recruit_pct']:.1f}%"
)


# ==========================================
# ANNUAL WORKFORCE TRENDS
# ==========================================

st.divider()

st.subheader("Historical Workforce Trends")

left, right = st.columns(2)


# ------------------------------------------
# DOCTOR DENSITY
# ------------------------------------------

with left:

    doctor_fig = px.line(
        df,
        x="year",
        y="doctors_per_1000",
        markers=True,
        title="Doctor Density",
        labels={
            "year": "Year",
            "doctors_per_1000": "Doctors per 1,000 population"
        }
    )

    style_chart(doctor_fig)

    st.plotly_chart(
        doctor_fig,
        use_container_width=True
    )


# ------------------------------------------
# NURSE DENSITY
# ------------------------------------------

with right:

    nurse_fig = px.line(
        df,
        x="year",
        y="nurses_per_1000",
        markers=True,
        title="Nurse Density",
        labels={
            "year": "Year",
            "nurses_per_1000": "Nurses per 1,000 population"
        }
    )

    style_chart(nurse_fig)

    st.plotly_chart(
        nurse_fig,
        use_container_width=True
    )


left, right = st.columns(2)


# ------------------------------------------
# VACANCY RATE
# ------------------------------------------

with left:

    vacancy_fig = px.line(
        df,
        x="year",
        y="vacancy_rate_pct",
        markers=True,
        title="Workforce Vacancy Rate",
        labels={
            "year": "Year",
            "vacancy_rate_pct": "Vacancy rate (%)"
        }
    )

    style_chart(vacancy_fig)

    st.plotly_chart(
        vacancy_fig,
        use_container_width=True
    )


# ------------------------------------------
# BURNOUT INDEX
# ------------------------------------------

with right:

    burnout_fig = px.line(
        df,
        x="year",
        y="burnout_index",
        markers=True,
        title="Workforce Burnout Index",
        labels={
            "year": "Year",
            "burnout_index": "Burnout index"
        }
    )

    style_chart(burnout_fig)

    st.plotly_chart(
        burnout_fig,
        use_container_width=True
    )


# ==========================================
# WORKFORCE CHANGE SINCE 2018
# ==========================================

st.divider()

st.subheader("Workforce Changes Since 2018")

baseline = df[df["year"] == 2018]

if not baseline.empty:

    baseline = baseline.iloc[0]

    changes = pd.DataFrame([
        {
            "Indicator": "Doctors per 1,000",
            "2018": baseline["doctors_per_1000"],
            "Latest": latest["doctors_per_1000"]
        },
        {
            "Indicator": "Nurses per 1,000",
            "2018": baseline["nurses_per_1000"],
            "Latest": latest["nurses_per_1000"]
        },
        {
            "Indicator": "Vacancy Rate (%)",
            "2018": baseline["vacancy_rate_pct"],
            "Latest": latest["vacancy_rate_pct"]
        },
        {
            "Indicator": "Burnout Index",
            "2018": baseline["burnout_index"],
            "Latest": latest["burnout_index"]
        },
        {
            "Indicator": "International Recruitment (%)",
            "2018": baseline["international_recruit_pct"],
            "Latest": latest["international_recruit_pct"]
        }
    ])

    changes["Absolute Change"] = (
        changes["Latest"] - changes["2018"]
    )

    st.dataframe(
        changes.round(3),
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "2018 baseline is unavailable for this selection."
    )


# ==========================================
# WORKFORCE-SERVICE PERFORMANCE RELATIONSHIPS
# ==========================================

st.divider()

st.subheader(
    "Workforce and Service-Delivery Relationships"
)

st.markdown(
    """
    Explore how workforce availability is associated
    with emergency department performance and
    elective-care waiting times across countries.
    """
)

st.caption(
    "This comparison uses population-weighted country-level "
    "annual data. It is separate from the selected location's "
    "workforce trend analysis."
)


# ------------------------------------------
# BENCHMARK YEAR
# ------------------------------------------

available_years = sorted(
    country_year["year"].unique()
)

selected_benchmark_year = st.selectbox(
    "Select comparison year",
    available_years,
    index=len(available_years) - 1
)


benchmark_data = country_year[
    country_year["year"] == selected_benchmark_year
].copy()


# ------------------------------------------
# SELECT VARIABLES
# ------------------------------------------

workforce_options = {
    "Doctors per 1,000": "doctors_per_1000",
    "Nurses per 1,000": "nurses_per_1000",
    "Vacancy Rate (%)": "vacancy_rate_pct",
    "Burnout Index": "burnout_index",
    "International Recruitment (%)": "international_recruit_pct"
}

performance_options = {
    "ED 4-Hour Performance (%)": "ed_4hr_pct",
    "Elective Waiting Time (weeks)": "elective_wait_weeks"
}


col1, col2 = st.columns(2)

with col1:

    selected_workforce = st.selectbox(
        "Workforce indicator",
        list(workforce_options.keys())
    )

with col2:

    selected_outcome = st.selectbox(
        "Service-performance indicator",
        list(performance_options.keys())
    )


x_column = workforce_options[selected_workforce]

y_column = performance_options[selected_outcome]


# ------------------------------------------
# CALCULATE SPEARMAN CORRELATION
# ------------------------------------------

plot_data = benchmark_data[
    [
        "country_name",
        "iso3",
        x_column,
        y_column
    ]
].dropna()


if len(plot_data) >= 3:

    rho, p_value = spearmanr(
        plot_data[x_column],
        plot_data[y_column]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Spearman Correlation",
        f"{rho:.3f}"
    )

    col2.metric(
        "P-value",
        (
            "< 0.001"
            if p_value < 0.001
            else f"{p_value:.3f}"
        )
    )

    col3.metric(
        "Countries Compared",
        len(plot_data)
    )

    # --------------------------------------
    # SCATTERPLOT
    # --------------------------------------

    relationship_fig = px.scatter(
        plot_data,
        x=x_column,
        y=y_column,
        hover_name="country_name",
        custom_data=["iso3"],
        labels={
            x_column: selected_workforce,
            y_column: selected_outcome
        },
        title=(
            f"{selected_workforce} vs "
            f"{selected_outcome}"
        )
    )

    relationship_fig.update_traces(
        marker=dict(size=10, opacity=0.8),
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            + selected_workforce + ": %{x:.3f}<br>"
            + selected_outcome + ": %{y:.3f}"
            + "<extra></extra>"
        )
    )

    style_chart(relationship_fig)

    st.plotly_chart(
        relationship_fig,
        use_container_width=True
    )

    st.caption(
        "Spearman correlation describes a monotonic association. "
        "The p-value is unadjusted and exploratory. "
        "Association does not establish causation."
    )

else:

    st.warning(
        "Insufficient country observations to calculate "
        "the selected relationship."
    )


# ==========================================
# INTERPRETATION SAFEGUARD
# ==========================================

st.divider()

st.info(
    """
    Workforce indicators are descriptive measures.
    Their relationships with service-performance indicators
    should not be interpreted as proof that staffing levels
    cause particular patient-flow outcomes.

    The dataset is synthetic and aggregated. It does not
    represent actual facility staffing or shift-level workforce
    availability.
    """
)