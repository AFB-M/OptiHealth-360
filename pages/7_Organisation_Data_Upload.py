import pandas as pd
import plotly.express as px
import streamlit as st
from src.chart_theme import (
    configure_plotly_theme,
    install_plotly_chart_styling
)

configure_plotly_theme()
install_plotly_chart_styling(st)

from src.organisation_upload import (
    ALL_COLUMNS,
    make_template,
    make_demo_data,
    validate_organisation_csv,
    generate_upload_recommendations,
)

st.set_page_config(page_title="Organisation Data Upload | OptiHealth 360", page_icon="📥", layout="wide")
st.title("Organisation Data Upload")
st.caption("Upload compatible operational data to generate organisation-specific analytics.")

st.warning(
    "Upload aggregated operational data only. Do not upload patient names, identifiers, diagnoses, "
    "staff names, contact details or other directly identifying personal information. "
    "Uploaded data is processed in this app session and is not saved to a permanent database by this feature."
)

st.markdown("### 1. Prepare your CSV")
st.write(
    "Use one row per facility-unit-month. The file should contain data for one organisation. "
    "Required columns cover workforce and activity; additional operational indicators are optional."
)
col_a, col_b = st.columns(2)
with col_a:
    st.download_button(
        "Download blank CSV template",
        data=make_template().to_csv(index=False).encode("utf-8"),
        file_name="optihealth_organisation_template.csv",
        mime="text/csv",
        use_container_width=True,
    )
with col_b:
    st.download_button(
        "Download fictional demo CSV",
        data=make_demo_data().to_csv(index=False).encode("utf-8"),
        file_name="optihealth_demo_data_FICTIONAL.csv",
        mime="text/csv",
        use_container_width=True,
    )

with st.expander("Column guide"):
    st.markdown("**Required columns**")
    st.dataframe(pd.DataFrame({
        "Column": ["organisation_name", "facility_name", "unit_name", "unit_type", "reporting_period", "activity_count", "doctors_fte", "nurses_fte"],
        "Meaning": [
            "One organisation per file", "Facility or hospital name", "Unit/department name", "Comparable unit category across facilities",
            "Month as YYYY-MM", "Monthly patient/service activity count", "Doctor full-time equivalents", "Nurse full-time equivalents"
        ]
    }), use_container_width=True, hide_index=True)
    st.markdown("**Optional columns**")
    st.write(", ".join(ALL_COLUMNS[8:]))
    st.caption("Required FTE columns let the system calculate staffing gaps. If omitted, the app will not infer a staffing shortage from headcount or workload alone.")

st.markdown("### 2. Upload and validate")
uploaded = st.file_uploader("Choose an organisation CSV file", type=["csv"])
if uploaded is None:
    st.info("Download the template or demo file above to see the expected structure.")
    st.stop()

try:
    raw = pd.read_csv(uploaded, encoding="utf-8-sig")
except Exception as exc:
    st.error(f"The file could not be read as a CSV: {exc}")
    st.stop()

clean, errors, warnings = validate_organisation_csv(raw)
if warnings:
    for warning in warnings:
        st.warning(warning)
if errors:
    st.error(f"Validation found {len(errors)} issue(s). Correct these and upload the CSV again.")
    for error in errors[:30]:
        st.write(f"- {error}")
    if len(errors) > 30:
        st.caption(f"Showing the first 30 of {len(errors)} validation issues.")
    st.stop()

st.success("CSV validation passed. The uploaded dataset is ready for analysis.")

latest_period = clean["reporting_period_date"].max()
latest = clean[clean["reporting_period_date"] == latest_period].copy()
organisation = clean["organisation_name"].iloc[0]
facilities = clean["facility_name"].nunique()
units = clean[["facility_name", "unit_name"]].drop_duplicates().shape[0]
periods = clean["reporting_period"].nunique()

st.markdown(f"### 3. Organisation analytics: {organisation}")
kpis = st.columns(4)
kpis[0].metric("Facilities", f"{facilities:,}")
kpis[1].metric("Facility-unit combinations", f"{units:,}")
kpis[2].metric("Reporting months", f"{periods:,}")
kpis[3].metric("Latest reporting month", latest_period.strftime("%Y-%m"))

summary_cols = ["facility_name", "unit_name", "unit_type", "activity_count", "doctors_fte", "nurses_fte", "doctor_gap_fte", "nurse_gap_fte", "staffing_gap_total_fte", "activity_per_clinical_fte", "bed_occupancy_pct", "icu_occupancy_pct", "ed_within_4h_pct", "elective_wait_weeks", "burnout_index"]
visible_cols = [c for c in summary_cols if c in latest.columns and latest[c].notna().any()]
st.markdown("#### Latest-period unit summary")
st.dataframe(latest[visible_cols], use_container_width=True, hide_index=True)

# Time-series analytics are shown only where the relevant optional indicator is present.
trend_metrics = [
    ("ed_within_4h_pct", "ED patients within 4 hours (%)"),
    ("elective_wait_weeks", "Median elective waiting time (weeks)"),
    ("icu_occupancy_pct", "ICU occupancy (%)"),
    ("burnout_index", "Burnout index"),
]
available_trends = [(c, label) for c, label in trend_metrics if c in clean.columns and clean[c].notna().any()]
if available_trends:
    st.markdown("#### Trends over reporting months")
    selected_metric = st.selectbox("Metric to chart", options=[c for c, _ in available_trends], format_func=lambda c: dict(available_trends)[c])
    trend = clean.groupby(["reporting_period", "reporting_period_date"], as_index=False)[selected_metric].mean().sort_values("reporting_period_date")
    fig = px.line(trend, x="reporting_period", y=selected_metric, markers=True, title=dict(available_trends)[selected_metric])
    fig.update_layout(xaxis_title="Reporting month", yaxis_title=dict(available_trends)[selected_metric])
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No optional time-series indicators were provided. Add ED, waiting-time, ICU or burnout fields to generate those charts.")

st.markdown("### 4. Recommendation Support Engine")
st.caption("Recommendations are generated from the latest reporting month. They are review options, not instructions. Comparisons across unit types are avoided for workload-per-FTE signals.")
recommendations = generate_upload_recommendations(clean)
for idx, rec in enumerate(recommendations, start=1):
    with st.container(border=True):
        head = st.columns([5, 1])
        head[0].subheader(f"{idx}. {rec['title']}")
        head[1].markdown(f"**{rec['priority']}**")
        st.markdown("**Evidence**")
        for signal in rec["signals"]:
            st.write(f"- {signal}")
        st.markdown("**Interpretation**")
        st.write(rec["interpretation"])
        st.markdown("**Possible options**")
        for option in rec["options"]:
            with st.expander(option["name"]):
                st.write(option["action"])
                st.markdown(f"**Trade-off / consideration:** {option['trade_off']}")
                if option.get("candidates"):
                    st.markdown("**Units to review (not automatic donor recommendations)**")
                    for candidate in option["candidates"]:
                        st.write(f"- {candidate}")
        st.markdown("**Additional information to confirm**")
        st.caption(rec["additional_data"])

st.caption(
    "Important: activity per FTE is only a rough workload proxy. Low activity does not prove excess staffing, "
    "and high activity does not establish unsafe staffing. Compare case mix, service hours, acuity, qualifications "
    "and local establishment requirements before acting."
)
