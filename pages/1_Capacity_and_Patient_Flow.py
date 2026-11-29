
import streamlit as st
import plotly.express as px

from src.data_service import get_processed_data
from src.chart_theme import (
    configure_plotly_theme,
    install_plotly_chart_styling
)

configure_plotly_theme()
install_plotly_chart_styling(st)

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.title("Capacity & Patient Flow")

st.markdown(
    """
    Examine health-system capacity and service-delivery
    indicators to identify potential areas of operational pressure.
    """
)

st.caption(
    "Historical analysis using synthetic country- and "
    "regional-level observations, 2018–2024."
)


# ==========================================
# CHART FORMATTING FUNCTION
# ==========================================

def polish_chart(fig, quarters):

    # Display approximately one label every four quarters
    ticks = quarters[::4]

    if quarters and quarters[-1] not in ticks:
        ticks.append(quarters[-1])

    # Consistent light chart appearance
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color="#263238"),
        height=360,
        margin=dict(
            l=20,
            r=20,
            t=65,
            b=65
        )
    )

    fig.update_xaxes(
        tickmode="array",
        tickvals=ticks,
        tickangle=-35,
        automargin=True,
        showgrid=False
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#E5E7EB"
    )

    return fig


# ==========================================
# LOAD DATA
# ==========================================

try:

    app_data = get_processed_data()

    performance = app_data["performance"]
    country_quarter = app_data["country_quarter"]

except Exception as error:

    st.error(f"Unable to load analytical data: {error}")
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
    performance["country_name"].dropna().unique()
)

selected_country = st.selectbox(
    "Select country",
    countries
)


# ==========================================
# SELECT COUNTRY OR REGION DATA
# ==========================================

if scope == "Country":

    df = country_quarter[
        country_quarter["country_name"] == selected_country
    ].copy()

    location_name = selected_country

else:

    regions = (
        performance[
            performance["country_name"] == selected_country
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

    selected_id = regions.loc[
        regions["region_label"] == selected_region,
        "system_id"
    ].iloc[0]

    df = performance[
        performance["system_id"] == selected_id
    ].copy()

    location_name = selected_region


df = (
    df.sort_values("date_id")
    .reset_index(drop=True)
)


# ==========================================
# TIME PERIOD FILTER
# ==========================================

st.divider()

minimum_year = int(df["year"].min())
maximum_year = int(df["year"].max())

selected_years = st.slider(
    "Select analysis period",
    min_value=minimum_year,
    max_value=maximum_year,
    value=(minimum_year, maximum_year),
    step=1
)

filtered = df[
    df["year"].between(
        selected_years[0],
        selected_years[1]
    )
].copy()

if filtered.empty:

    st.warning("No observations available for this selection.")
    st.stop()


# ==========================================
# CALCULATE BASELINE AND LATEST VALUES
# ==========================================

latest = (
    filtered.sort_values("date_id")
    .iloc[-1]
)

# Pre-pandemic baseline uses the full selected
# country's or region's history, not just the
# currently selected year range.

pre_baseline = df[
    df["pandemic_phase"] == "Pre-Pandemic"
]

if pre_baseline.empty:

    st.warning("Pre-pandemic baseline is unavailable.")
    st.stop()


ed_baseline = pre_baseline["ed_4hr_pct"].mean()

waiting_baseline = (
    pre_baseline["elective_wait_weeks"].mean()
)

icu_baseline = (
    pre_baseline["icu_occupancy_pct"].mean()
)

ed_delta = (
    latest["ed_4hr_pct"] - ed_baseline
)

waiting_delta = (
    latest["elective_wait_weeks"] - waiting_baseline
)

icu_delta = (
    latest["icu_occupancy_pct"] - icu_baseline
)


# ==========================================
# CAPACITY OVERVIEW
# ==========================================

st.divider()

st.subheader(
    f"Capacity Overview — {location_name}"
)

st.caption(
    f"Latest observation within selected period: "
    f"{latest['year_quarter']} | "
    "Changes compared with the pre-pandemic average."
)

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "ED 4-Hour Performance",
        f"{latest['ed_4hr_pct']:.1f}%",
        f"{ed_delta:+.1f} pp",
        delta_color="normal"
    )

with col2:

    st.metric(
        "Elective Waiting Time",
        f"{latest['elective_wait_weeks']:.1f} weeks",
        f"{waiting_delta:+.1f} weeks",
        delta_color="inverse"
    )

with col3:

    st.metric(
        "ICU Occupancy",
        f"{latest['icu_occupancy_pct']:.1f}%",
        f"{icu_delta:+.1f} pp",
        delta_color="off"
    )

with col4:

    st.metric(
        "Hospital Beds",
        f"{latest['beds_per_1000']:.2f}",
        "per 1,000 population",
        delta_color="off"
    )


# ==========================================
# HISTORICAL PERFORMANCE CHARTS
# ==========================================

st.divider()

st.subheader("Historical Capacity Performance")

quarters = filtered["year_quarter"].tolist()


# ------------------------------------------
# 1. EMERGENCY DEPARTMENT PERFORMANCE
# ------------------------------------------

st.markdown("#### Emergency Department Performance")

ed_fig = px.line(
    filtered,
    x="year_quarter",
    y="ed_4hr_pct",
    markers=True,
    labels={
        "year_quarter": "Quarter",
        "ed_4hr_pct": "Patients seen within 4 hours (%)"
    }
)

# Add pre-pandemic reference line
ed_fig.add_hline(
    y=ed_baseline,
    line_dash="dash",
    line_color="#E59B27",
    annotation_text="Pre-pandemic average",
    annotation_position="top left"
)

polish_chart(
    ed_fig,
    quarters
)

st.plotly_chart(
    ed_fig,
    use_container_width=True
)


# ------------------------------------------
# 2. ELECTIVE CARE WAITING TIME
# ------------------------------------------

st.markdown("#### Elective Care Waiting Time")

waiting_fig = px.line(
    filtered,
    x="year_quarter",
    y="elective_wait_weeks",
    markers=True,
    labels={
        "year_quarter": "Quarter",
        "elective_wait_weeks": "Waiting time (weeks)"
    }
)

# Add pre-pandemic reference line
waiting_fig.add_hline(
    y=waiting_baseline,
    line_dash="dash",
    line_color="#E59B27",
    annotation_text="Pre-pandemic average",
    annotation_position="top left"
)

polish_chart(
    waiting_fig,
    quarters
)

st.plotly_chart(
    waiting_fig,
    use_container_width=True
)


# ==========================================
# ADDITIONAL CAPACITY INDICATORS
# ==========================================

st.divider()

st.subheader("Additional Capacity Indicators")

col1, col2 = st.columns(2)


# ------------------------------------------
# 3. ICU OCCUPANCY
# ------------------------------------------

with col1:

    icu_fig = px.line(
        filtered,
        x="year_quarter",
        y="icu_occupancy_pct",
        markers=True,
        labels={
            "year_quarter": "Quarter",
            "icu_occupancy_pct": "Occupancy (%)"
        }
    )

    polish_chart(
        icu_fig,
        quarters
    )

    st.plotly_chart(
        icu_fig,
        use_container_width=True
    )


# ------------------------------------------
# 4. HOSPITAL BED AVAILABILITY
# ------------------------------------------

with col2:

    beds_fig = px.line(
        filtered,
        x="year_quarter",
        y="beds_per_1000",
        markers=True,
        labels={
            "year_quarter": "Quarter",
            "beds_per_1000": "Beds per 1,000 population"
        }
    )

    polish_chart(
        beds_fig,
        quarters
    )

    st.plotly_chart(
        beds_fig,
        use_container_width=True
    )


# ==========================================
# EXPLAINABLE CAPACITY-PRESSURE SIGNALS
# ==========================================

st.divider()

st.subheader("Potential Capacity-Pressure Signals")

st.caption(
    "Signals compare the latest observation with the "
    "selected location's pre-pandemic average. They are "
    "not clinical thresholds or proof of causation."
)

signals = []

if ed_delta < 0:

    signals.append(
        (
            "Emergency department performance",
            f"Performance is {abs(ed_delta):.1f} percentage "
            "points below its pre-pandemic average."
        )
    )


if waiting_delta > 0:

    signals.append(
        (
            "Elective care",
            f"Waiting time is {waiting_delta:.1f} weeks "
            "above its pre-pandemic average."
        )
    )


if not signals:

    st.success(
        "Neither ED performance nor elective waiting time "
        "is worse than its pre-pandemic average in the "
        "latest selected observation."
    )

else:

    for title, message in signals:

        st.warning(
            f"**{title}:** {message}"
        )


# ICU interpretation
st.info(
    f"**ICU context:** Occupancy is {icu_delta:+.1f} "
    "percentage points different from the pre-pandemic "
    "average. Occupancy reflects utilization and should "
    "not automatically be interpreted as inadequate capacity."
)


# ==========================================
# INTERPRETATION SAFEGUARD
# ==========================================

st.divider()

st.caption(
    """
    OptiHealth 360 uses synthetic, aggregated data.
    These indicators support exploratory comparisons
    and further investigation. They do not establish
    the causes of observed performance changes or
    provide real-time hospital capacity assessments.
    """
)