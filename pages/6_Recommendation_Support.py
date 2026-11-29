import streamlit as st
import pandas as pd

from src.health_data import load_reference_tables, build_recommendation_context
from src.recommendation_engine import generate_recommendations

st.set_page_config(page_title="Recommendation Support | OptiHealth 360", page_icon="🧭", layout="wide")
st.title("Recommendation Support")
st.caption("Translate detected pressure signals into explainable options for management review.")

st.info(
    "This is an exploratory, rule-based prototype using synthetic country/region-level data. "
    "Recommendations are prompts for investigation, not instructions or validated standards. "
    "The current dataset cannot identify understaffed hospital units or shifts."
)

try:
    tables = load_reference_tables()
except Exception as exc:
    st.error(f"Reference data could not be loaded: {exc}")
    st.stop()

countries = sorted(tables["country"]["country_name"].dropna().unique().tolist())
country = st.selectbox("Country", countries, index=(countries.index("Nigeria") if "Nigeria" in countries else 0))
regions = tables["health_system"].merge(
    tables["country"][["country_id", "country_name"]], on="country_id", how="left"
)
region_names = sorted(regions.loc[regions["country_name"] == country, "system_name"].dropna().unique().tolist())
region_options = ["All regions (country aggregate)"] + region_names
region = st.selectbox("Geographic scope", region_options)

max_year = int(tables["date"]["year"].max())
min_year = int(tables["date"]["year"].min())
year = st.slider("Latest year to assess", min_year, max_year, max_year)

try:
    context = build_recommendation_context(tables, country, region, year)
    recommendations = generate_recommendations(context)
except Exception as exc:
    st.error(f"Could not generate recommendations for this selection: {exc}")
    st.stop()

st.markdown(f"**Assessment period:** {context['period_label']}  ")
st.markdown(f"**Workforce survey used:** {context['workforce_year'] if context['workforce_year'] else 'Not available'}")
st.markdown("### Current indicators")
current = context["current"]
baseline = context["baseline"]
workforce = context["workforce_current"]
cols = st.columns(4)
metric_cards = [
    ("ED within 4 hours", current.get("ed_4hr_pct"), "%", baseline.get("ed_4hr_pct"), "Baseline"),
    ("Elective waiting time", current.get("elective_wait_weeks"), " weeks", baseline.get("elective_wait_weeks"), "Baseline"),
    ("ICU occupancy", current.get("icu_occupancy_pct"), "%", None, ""),
    ("Workforce vacancy", workforce.get("vacancy_rate_pct"), "%", None, ""),
]
for col, (label, value, unit, base, base_label) in zip(cols, metric_cards):
    with col:
        if pd.notna(value):
            st.metric(label, f"{float(value):.1f}{unit}")
            if base is not None and pd.notna(base):
                difference = float(value) - float(base)
                unit_delta = "percentage points" if unit == "%" else "weeks"
                st.caption(f"Change vs pre-pandemic average: {difference:+.1f} {unit_delta}")
        else:
            st.metric(label, "Not available")

st.markdown("### Generated recommendations")
st.caption(
    "The rules use (a) a five-percentage-point ED decline and two-week waiting-time increase versus the selected geography's pre-pandemic average, "
    "and/or (b) the lower/upper quartile of the synthetic reference sample. These are prototype heuristics, not clinical or policy thresholds."
)

for idx, recommendation in enumerate(recommendations, start=1):
    priority = recommendation["priority"]
    with st.container(border=True):
        header_cols = st.columns([5, 1])
        with header_cols[0]:
            st.subheader(f"{idx}. {recommendation['title']}")
        with header_cols[1]:
            st.markdown(f"**{priority}**")
        st.markdown("**Evidence detected**")
        for signal in recommendation["signals"]:
            st.write(f"- {signal}")
        st.markdown("**Why this matters**")
        st.write(recommendation["interpretation"])
        st.markdown("**Possible management options**")
        for option in recommendation["options"]:
            with st.expander(option["name"]):
                st.write(option["action"])
                st.markdown(f"**Trade-off / consideration:** {option['trade_off']}")
        st.markdown("**Additional data needed before acting**")
        st.caption(recommendation["additional_data"])

st.markdown("### What this version can and cannot recommend")
left, right = st.columns(2)
with left:
    st.markdown("**Can currently support**")
    st.write("- Review workforce availability and retention at country/region level.")
    st.write("- Investigate ED flow, elective-care backlog and critical-care capacity.")
    st.write("- Compare signals with the selected geography's baseline and sample-relative benchmarks.")
with right:
    st.markdown("**Needs additional facility-level data**")
    st.write("- Identify specific understaffed units or shifts.")
    st.write("- Identify safe donor units for staff redistribution.")
    st.write("- Estimate recruitment costs, incentives or the impact of operational interventions.")

st.caption(
    "Management teams retain the decision. Validate all signals against local data, staffing requirements, "
    "clinical governance and applicable policies. No recommendation should be implemented from this synthetic dataset alone."
)
