
import streamlit as st
import pandas as pd
import plotly.express as px
from scipy.stats import pearsonr, spearmanr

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

st.title("Pandemic Resilience")

st.markdown(
    """
    Examine how health systems experienced acute pandemic
    disruption and how much deterioration remained
    after the pandemic period.
    """
)

st.caption(
    "Comparative resilience analysis using synthetic "
    "country-level data, 2018–2024."
)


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
        margin=dict(l=20, r=20, t=60, b=50)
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
# LOAD DATA
# ==========================================

try:

    app_data = get_processed_data()

    resilience = app_data["country_resilience"]

    country_phase = app_data["country_phase"]

    global_quarter = app_data["global_quarter"]

except Exception as error:

    st.error(
        f"Unable to load resilience data: {error}"
    )

    st.stop()


# ==========================================
# CORRELATION ANALYSIS
# ==========================================

x = resilience[
    "pandemic_shock_burden_index"
]

y = resilience[
    "post_pandemic_residual_burden_index"
]

pearson_r, pearson_p = pearsonr(x, y)

spearman_rho, spearman_p = spearmanr(x, y)


# ==========================================
# KEY FINDINGS
# ==========================================

st.divider()

st.subheader("Resilience Overview")

highest_shock = resilience.loc[
    resilience["pandemic_shock_burden_index"].idxmax()
]

highest_residual = resilience.loc[
    resilience["post_pandemic_residual_burden_index"].idxmax()
]

col1, col2, col3 = st.columns(3)

col1.metric(
    "Countries Analysed",
    len(resilience)
)

col2.metric(
    "Highest Acute Shock",
    highest_shock["country_name"],
    f"{highest_shock['pandemic_shock_burden_index']:.3f}"
)

col3.metric(
    "Highest Residual Burden",
    highest_residual["country_name"],
    f"{highest_residual['post_pandemic_residual_burden_index']:.3f}"
)


# ==========================================
# TABS
# ==========================================

overview_tab, profile_tab, ranking_tab, trends_tab = st.tabs(
    [
        "Shock vs Residual Burden",
        "Country Profile",
        "Country Comparisons",
        "Global Phase Trends"
    ]
)


# ==========================================
# TAB 1: SHOCK VS RESIDUAL BURDEN
# ==========================================

with overview_tab:

    st.subheader(
        "Acute Shock vs Post-Pandemic Residual Burden"
    )

    st.markdown(
        """
        Examine whether countries with higher acute shock
        burdens also experienced greater persistent
        deterioration after the pandemic period.
        """
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Pearson Correlation",
        f"{pearson_r:.3f}"
    )

    col2.metric(
        "Spearman Correlation",
        f"{spearman_rho:.3f}"
    )

    col3.metric(
        "Countries Compared",
        len(resilience)
    )

    st.caption(
        f"Pearson p-value: {pearson_p:.3f} | "
        f"Spearman p-value: {spearman_p:.3f}"
    )

    scatter = px.scatter(
        resilience,
        x="pandemic_shock_burden_index",
        y="post_pandemic_residual_burden_index",
        color="who_region",
        hover_name="country_name",
        labels={
            "pandemic_shock_burden_index":
                "Acute Shock Burden Index",
            "post_pandemic_residual_burden_index":
                "Post-Pandemic Residual Burden Index",
            "who_region": "WHO Region"
        },
        title="Country-level pandemic burden comparison"
    )

    scatter.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    scatter.add_vline(
        x=0,
        line_dash="dash",
        line_color="gray"
    )

    style_chart(scatter, 550)

    st.plotly_chart(
        scatter,
        use_container_width=True
    )

    st.info(
        """
        Both indices are relative to the 32-country sample.
        Positive values indicate above-average burden;
        negative values indicate below-average burden.

        The relationship between the two indices is exploratory.
        Acute shock does not automatically predict persistent
        deterioration.
        """
    )


# ==========================================
# TAB 2: COUNTRY PROFILE
# ==========================================

with profile_tab:

    st.subheader("Country Resilience Profile")

    countries = sorted(
        resilience["country_name"].unique()
    )

    default_country = (
        "Nigeria"
        if "Nigeria" in countries
        else countries[0]
    )

    selected_country = st.selectbox(
        "Select country",
        countries,
        index=countries.index(default_country),
        key="resilience_country"
    )

    country = resilience[
        resilience["country_name"] == selected_country
    ].iloc[0]

    col1, col2 = st.columns(2)

    col1.metric(
        "Acute Shock Burden",
        f"{country['pandemic_shock_burden_index']:.3f}"
    )

    col2.metric(
        "Post-Pandemic Residual Burden",
        f"{country['post_pandemic_residual_burden_index']:.3f}"
    )

    # Select the country's phase observations
    country_data = country_phase[
        country_phase["country_name"] == selected_country
    ].copy()

    phase_order = [
        "Pre-Pandemic",
        "Acute Pandemic",
        "Recovery",
        "Post-Pandemic"
    ]

    country_data["pandemic_phase"] = pd.Categorical(
        country_data["pandemic_phase"],
        categories=phase_order,
        ordered=True
    )

    country_data = country_data.sort_values(
        "pandemic_phase"
    )

    st.markdown("#### Performance Across Pandemic Phases")

    metric_options = {
        "ED 4-Hour Performance": "ed_4hr_pct",
        "Elective Waiting Time": "elective_wait_weeks",
        "ICU Occupancy": "icu_occupancy_pct",
        "Excess Mortality": "excess_mortality_per_100k"
    }

    selected_metric = st.selectbox(
        "Select indicator",
        list(metric_options.keys()),
        key="profile_metric"
    )

    metric = metric_options[selected_metric]

    fig = px.line(
        country_data,
        x="pandemic_phase",
        y=metric,
        markers=True,
        title=f"{selected_metric} across pandemic phases",
        labels={
            "pandemic_phase": "Pandemic Phase",
            metric: selected_metric
        }
    )

    style_chart(fig)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Changes relative to pre-pandemic average
    st.markdown("#### Changes Relative to Pre-Pandemic Baseline")

    change_columns = [
        ("ICU Occupancy", "icu_occupancy_pct"),
        ("ED Performance", "ed_4hr_pct"),
        ("Elective Waiting Time", "elective_wait_weeks"),
        ("Excess Mortality", "excess_mortality_per_100k")
    ]

    rows = []

    for label, column in change_columns:

        row = {"Indicator": label}

        for phase in [
            "acute_pandemic",
            "recovery",
            "post_pandemic"
        ]:

            key = f"{column}__{phase}_minus_pre"

            row[phase.replace("_", " ").title()] = (
                country[key]
            )

        rows.append(row)

    comparison = pd.DataFrame(rows)

    st.dataframe(
        comparison.round(3),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# TAB 3: COUNTRY COMPARISONS
# ==========================================

with ranking_tab:

    st.subheader("Country Burden Comparisons")

    selected_index = st.selectbox(
        "Select burden index",
        [
            "pandemic_shock_burden_index",
            "post_pandemic_residual_burden_index"
        ],
        format_func=lambda value: (
            "Acute Pandemic Shock Burden"
            if value == "pandemic_shock_burden_index"
            else "Post-Pandemic Residual Burden"
        )
    )

    ranking = resilience.sort_values(
        selected_index,
        ascending=False
    ).copy()

    ranking_fig = px.bar(
        ranking,
        x=selected_index,
        y="country_name",
        orientation="h",
        color="who_region",
        labels={
            selected_index: "Relative Burden Index",
            "country_name": "Country",
            "who_region": "WHO Region"
        },
        title="Country burden comparison"
    )

    ranking_fig.add_vline(
        x=0,
        line_dash="dash",
        line_color="gray",
        annotation_text="Sample average"
    )

    ranking_fig.update_yaxes(
        categoryorder="array",
        categoryarray=ranking[
            "country_name"
        ].tolist(),
        autorange="reversed"
    )

    style_chart(ranking_fig, 750)

    st.plotly_chart(
        ranking_fig,
        use_container_width=True
    )

    with st.expander("View country rankings"):

        st.dataframe(
            ranking[
                [
                    "country_name",
                    "who_region",
                    "income_group",
                    "pandemic_shock_burden_index",
                    "post_pandemic_residual_burden_index"
                ]
            ].round(3),
            use_container_width=True,
            hide_index=True
        )


# ==========================================
# TAB 4: GLOBAL PANDEMIC PHASE TRENDS
# ==========================================

with trends_tab:

    st.subheader("Global Health-System Trends")

    metric_options = {
        "ED 4-Hour Performance": "ed_4hr_pct",
        "Elective Waiting Time": "elective_wait_weeks",
        "ICU Occupancy": "icu_occupancy_pct",
        "Excess Mortality": "excess_mortality_per_100k"
    }

    global_metric_label = st.selectbox(
        "Select global indicator",
        list(metric_options.keys()),
        key="global_metric"
    )

    global_metric = metric_options[global_metric_label]

    trend_fig = px.line(
        global_quarter,
        x="year_quarter",
        y=global_metric,
        color="pandemic_phase",
        markers=True,
        labels={
            "year_quarter": "Quarter",
            global_metric: global_metric_label,
            "pandemic_phase": "Pandemic Phase"
        },
        title=f"Global {global_metric_label} trend"
    )

    style_chart(trend_fig, 500)

    st.plotly_chart(
        trend_fig,
        use_container_width=True
    )

    phase_summary = (
        global_quarter
        .groupby("pandemic_phase", as_index=False)
        .agg(
            mean_value=(global_metric, "mean"),
            quarter_count=("date_id", "count")
        )
    )

    phase_order = [
        "Pre-Pandemic",
        "Acute Pandemic",
        "Recovery",
        "Post-Pandemic"
    ]

    phase_summary["pandemic_phase"] = pd.Categorical(
        phase_summary["pandemic_phase"],
        categories=phase_order,
        ordered=True
    )

    phase_summary = phase_summary.sort_values(
        "pandemic_phase"
    )

    st.markdown("#### Average by Pandemic Phase")

    st.dataframe(
        phase_summary.round(3),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# INTERPRETATION SAFEGUARD
# ==========================================

st.divider()

st.info(
    """
    The pandemic burden indices are composite, sample-relative
    measures constructed from standardized synthetic indicators.
    They are not validated resilience scores or measures of
    real-world national performance.

    A country with a lower relative burden index is not
    necessarily a more resilient health system in absolute terms.
    """
)