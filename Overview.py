
import streamlit as st
import plotly.express as px
import pandas as pd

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

st.set_page_config(
    page_title="OptiHealth 360 | Overview",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# LOAD ANALYTICAL DATA
# ==========================================

try:
    app_data = get_processed_data()

    global_quarter = app_data["global_quarter"]

except Exception as error:

    st.error(
        f"Unable to prepare OptiHealth 360 data: {error}"
    )

    st.stop()


# ==========================================
# HEADER
# ==========================================

st.title("OptiHealth 360")

st.subheader("Capacity & Patient-Flow Intelligence")

st.markdown(
    """
    Explore health-system capacity, workforce availability,
    and service-delivery performance to identify areas
    that may require attention.
    """
)

st.caption(
    "Synthetic hackathon dataset | "
    "32 countries | 212 regions | 2018–2024"
)

st.warning(
    "OptiHealth 360 uses synthetic, aggregated data. "
    "It is an exploratory decision-support prototype, "
    "not a real-time hospital monitoring or clinical "
    "decision system."
)


# ==========================================
# PANDEMIC PHASE FILTER
# ==========================================

st.divider()

st.subheader("Explore Health-System Trends")

phase_order = [
    "All phases",
    "Pre-Pandemic",
    "Acute Pandemic",
    "Recovery",
    "Post-Pandemic"
]

selected_phase = st.selectbox(
    "Select pandemic phase",
    phase_order
)


# ==========================================
# FILTER QUARTERLY DATA
# ==========================================

if selected_phase == "All phases":

    chart_data = global_quarter.copy()

else:

    chart_data = global_quarter[
        global_quarter["pandemic_phase"]
        == selected_phase
    ].copy()


chart_data = (
    chart_data
    .sort_values("date_id")
    .reset_index(drop=True)
)


# ==========================================
# DISPLAY FILTERED RESULTS IMMEDIATELY
# ==========================================

st.divider()

if selected_phase == "All phases":

    st.subheader("Historical Trends — All Pandemic Phases")

else:

    st.subheader(
        f"Historical Trends — {selected_phase}"
    )

st.caption(
    f"Showing {len(chart_data)} quarterly observations "
    "for the selected phase."
)

if chart_data.empty:

    st.warning(
        "No observations are available for this phase."
    )

else:

    left, right = st.columns(2)

    # --------------------------------------
    # EMERGENCY DEPARTMENT PERFORMANCE
    # --------------------------------------

    with left:

        st.markdown(
            "**Emergency Department Performance**"
        )

        ed_fig = px.line(
            chart_data,
            x="year_quarter",
            y="ed_4hr_pct",
            markers=True,
            labels={
                "year_quarter": "Quarter",
                "ed_4hr_pct": "Patients seen within 4 hours (%)"
            }
        )

        ed_fig.update_layout(
            template="plotly_white",
            paper_bgcolor="white",
            plot_bgcolor="white",
            height=380,
            margin=dict(
                l=20,
                r=20,
                t=35,
                b=45
            ),
            showlegend=False,
            hovermode="x unified"
        )

        ed_fig.update_yaxes(
            range=[0, 100],
            showgrid=True,
            gridcolor="#E5E7EB"
        )

        ed_fig.update_xaxes(
            tickangle=-30
        )

        st.plotly_chart(
            ed_fig,
            use_container_width=True
        )


    # --------------------------------------
    # ELECTIVE WAITING TIME
    # --------------------------------------

    with right:

        st.markdown(
            "**Elective Care Waiting Time**"
        )

        waiting_fig = px.line(
            chart_data,
            x="year_quarter",
            y="elective_wait_weeks",
            markers=True,
            labels={
                "year_quarter": "Quarter",
                "elective_wait_weeks": "Waiting time (weeks)"
            }
        )

        waiting_fig.update_layout(
            template="plotly_white",
            paper_bgcolor="white",
            plot_bgcolor="white",
            height=380,
            margin=dict(
                l=20,
                r=20,
                t=35,
                b=45
            ),
            showlegend=False,
            hovermode="x unified"
        )

        waiting_fig.update_yaxes(
            showgrid=True,
            gridcolor="#E5E7EB"
        )

        waiting_fig.update_xaxes(
            tickangle=-30
        )

        st.plotly_chart(
            waiting_fig,
            use_container_width=True
        )


# ==========================================
# LATEST PERFORMANCE
# ==========================================

st.divider()

st.markdown("### Latest Available Performance")

# Latest quarter across the entire dataset
latest = (
    global_quarter
    .sort_values("date_id")
    .iloc[-1]
)

# Pre-pandemic global baseline
pre_baseline = (
    global_quarter[
        global_quarter["pandemic_phase"]
        == "Pre-Pandemic"
    ]
    .mean(numeric_only=True)
)

ed_delta = (
    latest["ed_4hr_pct"]
    - pre_baseline["ed_4hr_pct"]
)

waiting_delta = (
    latest["elective_wait_weeks"]
    - pre_baseline["elective_wait_weeks"]
)

icu_delta = (
    latest["icu_occupancy_pct"]
    - pre_baseline["icu_occupancy_pct"]
)

st.caption(
    f"Latest available quarter: {latest['year_quarter']}. "
    "These headline indicators are not filtered by the "
    "selected pandemic phase."
)


# ==========================================
# KEY PERFORMANCE INDICATORS
# ==========================================

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "ED 4-Hour Performance",
        f"{latest['ed_4hr_pct']:.1f}%",
        delta=f"{ed_delta:+.1f} percentage points",
        delta_color="normal"
    )

with col2:

    st.metric(
        "Elective Waiting Time",
        f"{latest['elective_wait_weeks']:.1f} weeks",
        delta=f"{waiting_delta:+.1f} weeks",
        delta_color="inverse"
    )

with col3:

    st.metric(
        "ICU Occupancy",
        f"{latest['icu_occupancy_pct']:.1f}%",
        delta=f"{icu_delta:+.1f} percentage points",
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
# PANDEMIC PHASE COMPARISON
# ==========================================

st.divider()

st.markdown(
    "### Performance Across Pandemic Phases"
)

phase_summary = (
    global_quarter
    .groupby("pandemic_phase", as_index=False)
    .agg(
        ed_performance=("ed_4hr_pct", "mean"),
        waiting_time=("elective_wait_weeks", "mean"),
        icu_occupancy=("icu_occupancy_pct", "mean")
    )
)

phase_summary["pandemic_phase"] = pd.Categorical(
    phase_summary["pandemic_phase"],
    categories=[
        "Pre-Pandemic",
        "Acute Pandemic",
        "Recovery",
        "Post-Pandemic"
    ],
    ordered=True
)

phase_summary = (
    phase_summary
    .sort_values("pandemic_phase")
)


phase_fig = px.bar(
    phase_summary,
    x="pandemic_phase",
    y="ed_performance",
    labels={
        "pandemic_phase": "Pandemic phase",
        "ed_performance": "ED 4-hour performance (%)"
    },
    text_auto=".1f"
)

phase_fig.update_layout(
    template="plotly_white",
    paper_bgcolor="white",
    plot_bgcolor="white",
    height=380,
    showlegend=False
)

phase_fig.update_yaxes(
    range=[0, 100]
)

st.plotly_chart(
    phase_fig,
    use_container_width=True
)


# ==========================================
# AUTOMATED OBSERVATIONS
# ==========================================

st.divider()

st.markdown(
    "### Signals Requiring Attention"
)

st.caption(
    "Observations are relative to the dataset's "
    "pre-pandemic average, not clinical thresholds."
)

if ed_delta < 0:

    st.warning(
        f"**Emergency department performance:** "
        f"The latest value is {abs(ed_delta):.1f} "
        "percentage points below the pre-pandemic average."
    )

if waiting_delta > 0:

    st.warning(
        f"**Elective care:** Waiting time is "
        f"{waiting_delta:.1f} weeks above the "
        "pre-pandemic average."
    )

if icu_delta > 0:

    st.info(
        f"**ICU utilization:** Occupancy is "
        f"{icu_delta:.1f} percentage points above "
        "the pre-pandemic average. This indicates "
        "a change in utilization, not necessarily "
        "inadequate capacity."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "OptiHealth 360 | Capacity & Patient-Flow Intelligence | "
    "Exploratory analytics using synthetic data."
)