
import streamlit as st
import pandas as pd

from src.data_service import get_processed_data


# ==========================================
# PAGE HEADER
# ==========================================

st.title("Methodology & Data")

st.markdown(
    """
    Understand the datasets, analytical methods, indicator
    definitions and limitations behind OptiHealth 360.
    """
)

st.caption(
    "Transparency, reproducibility and responsible "
    "interpretation of health-system analytics."
)


# ==========================================
# LOAD DATA
# ==========================================

try:

    app_data = get_processed_data()

    source = app_data["source"]

    performance = app_data["performance"]

    workforce = app_data["workforce"]

    regional_annual = app_data["regional_annual"]

    country_year = app_data["country_year"]

    country_quarter = app_data["country_quarter"]

    global_quarter = app_data["global_quarter"]

    resilience = app_data["country_resilience"]

except Exception as error:

    st.error(
        f"Unable to load methodology information: {error}"
    )

    st.stop()


# ==========================================
# PROTOTYPE NOTICE
# ==========================================

st.divider()

st.warning(
    """
    **Important data disclosure**

    OptiHealth 360 uses synthetic hackathon data. Country names,
    regional structures and associated metadata are supplied
    as reference attributes, but the healthcare measurements
    are simulated.

    The results must not be interpreted as verified real-world
    national or regional health-system performance.
    """
)


# ==========================================
# TABS
# ==========================================

data_tab, method_tab, indicator_tab, limitation_tab = st.tabs(
    [
        "Data Sources",
        "Analytical Methodology",
        "Indicator Definitions",
        "Limitations"
    ]
)


# ==========================================
# TAB 1: DATA SOURCES
# ==========================================

with data_tab:

    st.subheader("Original Dataset Inventory")

    st.markdown(
        """
        OptiHealth 360 uses five interconnected CSV datasets
        supplied for the hackathon.
        """
    )

    source_tables = [
        {
            "Dataset": "Country Dimension",
            "Description": "Country identifiers and metadata",
            "Key": "country",
        },
        {
            "Dataset": "Date Dimension",
            "Description": "Quarterly and annual time information",
            "Key": "date",
        },
        {
            "Dataset": "Health System",
            "Description": "Regional health-system characteristics",
            "Key": "health_system",
        },
        {
            "Dataset": "Health Performance",
            "Description": "Quarterly health-service and outcome indicators",
            "Key": "health_performance",
        },
        {
            "Dataset": "Workforce",
            "Description": "Annual regional workforce indicators",
            "Key": "workforce",
        }
    ]

    inventory = []

    for item in source_tables:

        df = source[item["Key"]]

        inventory.append(
            {
                "Dataset": item["Dataset"],
                "Description": item["Description"],
                "Records": len(df),
                "Columns": len(df.columns),
                "Missing Values": int(
                    df.isnull().sum().sum()
                ),
                "Duplicate Rows": int(
                    df.duplicated().sum()
                )
            }
        )

    st.dataframe(
        pd.DataFrame(inventory),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Data Coverage")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Countries",
        source["country"]["country_id"].nunique()
    )

    c2.metric(
        "Regions",
        source["health_system"]["system_id"].nunique()
    )

    c3.metric(
        "Quarterly Periods",
        source["date"]["date_id"].nunique()
    )

    st.markdown("#### Time Coverage")

    date_table = global_quarter.sort_values("date_id")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "First Quarter",
        date_table["year_quarter"].iloc[0]
    )

    c2.metric(
        "Last Quarter",
        date_table["year_quarter"].iloc[-1]
    )

    c3.metric(
        "Annual Workforce Coverage",
        f"{workforce['survey_year'].min()}–"
        f"{workforce['survey_year'].max()}"
    )

    st.divider()

    st.subheader("Derived Analytical Datasets")

    derived = pd.DataFrame([
        {
            "Dataset": "Integrated Performance",
            "Records": len(performance),
            "Columns": performance.shape[1]
        },
        {
            "Dataset": "Integrated Workforce",
            "Records": len(workforce),
            "Columns": workforce.shape[1]
        },
        {
            "Dataset": "Annual Regional",
            "Records": len(regional_annual),
            "Columns": regional_annual.shape[1]
        },
        {
            "Dataset": "Country-Year",
            "Records": len(country_year),
            "Columns": country_year.shape[1]
        },
        {
            "Dataset": "Country-Quarter",
            "Records": len(country_quarter),
            "Columns": country_quarter.shape[1]
        },
        {
            "Dataset": "Global-Quarter",
            "Records": len(global_quarter),
            "Columns": global_quarter.shape[1]
        },
        {
            "Dataset": "Country Resilience",
            "Records": len(resilience),
            "Columns": resilience.shape[1]
        }
    ])

    st.dataframe(
        derived,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# TAB 2: ANALYTICAL METHODOLOGY
# ==========================================

with method_tab:

    st.subheader("Data Integration")

    st.markdown(
        """
        The five source tables were integrated through
        their relational identifiers to create regional,
        country-level and global analytical datasets.
        """
    )

    st.markdown(
        """
        **Principal relationships**

        - Country dimension: `country_id`
        - Date dimension: `date_id`
        - Health-system dimension: `system_id`
        - Performance records: linked through system, country
          and date identifiers.
        - Workforce records: linked through system, country
          and survey-year/date information.
        """
    )

    st.divider()

    st.subheader("Annual Regional Aggregation")

    st.markdown(
        """
        Quarterly performance observations were averaged
        into annual regional values.

        Each region has four quarterly performance
        observations per year. These annual averages were
        then joined with the corresponding annual workforce
        records using region, country and year identifiers.
        """
    )

    st.divider()

    st.subheader("Population-Weighted Aggregation")

    st.markdown(
        """
        Regional observations were aggregated into
        country-level and global estimates using regional
        population as the weighting variable.
        """
    )

    st.code(
        """
Weighted average =
    Sum(Regional indicator × Regional population)
    -----------------------------------------------
             Sum(Regional population)
        """,
        language="text"
    )

    st.markdown(
        """
        This approach prevents every region from receiving
        equal influence regardless of its population.

        However, population weighting is an approximation
        for indicators whose actual denominators may differ
        from total population.
        """
    )

    st.divider()

    st.subheader("Statistical Analysis")

    st.markdown(
        """
        **Descriptive statistics**

        Means, medians, standard deviations, quartiles,
        minimums and maximums were used to explore the
        distribution of indicators.

        **Correlation analysis**

        Pearson and Spearman correlations were used to
        examine relationships between workforce availability
        and service-performance indicators.

        Benjamini–Hochberg false-discovery-rate correction
        was used in the exploratory 24-comparison correlation
        analysis.

        Correlations are exploratory and do not establish
        causation.
        """
    )

    st.divider()

    st.subheader("Pandemic Phase Classification")

    phases = (
        global_quarter
        .groupby("pandemic_phase")
        .size()
        .reset_index(name="Quarter Count")
    )

    phase_order = [
        "Pre-Pandemic",
        "Acute Pandemic",
        "Recovery",
        "Post-Pandemic"
    ]

    phases["order"] = phases["pandemic_phase"].map(
        {
            phase: index
            for index, phase in enumerate(phase_order)
        }
    )

    phases = (
        phases
        .sort_values("order")
        .drop(columns="order")
    )

    st.dataframe(
        phases,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Phase classification follows the pandemic-phase "
        "labels supplied in the dataset."
    )

    st.divider()

    st.subheader("Pandemic Burden Indices")

    st.markdown(
        """
        Two composite indices were constructed at country level:

        **1. Pandemic Shock Burden Index**

        Combines four standardized acute-phase changes:

        - Increase in ICU occupancy.
        - Decline in ED 4-hour performance.
        - Increase in elective waiting time.
        - Increase in excess mortality.

        **2. Post-Pandemic Residual Burden Index**

        Uses the corresponding four changes during the
        post-pandemic phase relative to the pre-pandemic
        baseline.

        Each component was converted into a z-score
        across the 32 countries. The four standardized
        indicators were then equally weighted and averaged.
        """
    )

    st.info(
        """
        A higher index indicates greater relative burden
        within the 32-country sample. These are exploratory
        composite measures, not validated health-system
        resilience scores.
        """
    )


# ==========================================
# TAB 3: INDICATOR DEFINITIONS
# ==========================================

with indicator_tab:

    st.subheader("Capacity and Service-Performance Indicators")

    capacity_definitions = pd.DataFrame([
        {
            "Indicator": "Beds per 1,000",
            "Description": "Hospital beds relative to population.",
            "Unit": "Per 1,000 population"
        },
        {
            "Indicator": "ICU Occupancy",
            "Description": "Percentage of ICU capacity occupied.",
            "Unit": "Percentage"
        },
        {
            "Indicator": "ED 4-Hour Performance",
            "Description": "Percentage of patients seen within four hours.",
            "Unit": "Percentage"
        },
        {
            "Indicator": "Elective Waiting Time",
            "Description": "Average waiting time for elective care.",
            "Unit": "Weeks"
        },
        {
            "Indicator": "Excess Mortality",
            "Description": "Excess deaths relative to the reference baseline.",
            "Unit": "Per 100,000"
        },
        {
            "Indicator": "Mortality",
            "Description": "Recorded mortality rate.",
            "Unit": "Per 1,000"
        },
        {
            "Indicator": "30-Day Readmission",
            "Description": "Patients readmitted within 30 days.",
            "Unit": "Percentage"
        },
        {
            "Indicator": "Average Length of Stay",
            "Description": "Average duration of hospital stay.",
            "Unit": "Days"
        },
        {
            "Indicator": "Health Spending",
            "Description": "Healthcare spending per capita.",
            "Unit": "USD"
        }
    ])

    st.dataframe(
        capacity_definitions,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Workforce Indicators")

    workforce_definitions = pd.DataFrame([
        {
            "Indicator": "Doctors per 1,000",
            "Description": "Doctor density relative to population."
        },
        {
            "Indicator": "Nurses per 1,000",
            "Description": "Nurse density relative to population."
        },
        {
            "Indicator": "Vacancy Rate",
            "Description": "Percentage of workforce positions unfilled."
        },
        {
            "Indicator": "Burnout Index",
            "Description": "Synthetic measure of workforce burnout."
        },
        {
            "Indicator": "International Recruitment",
            "Description": "Percentage associated with international recruitment."
        }
    ])

    st.dataframe(
        workforce_definitions,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Interpreting Indicator Direction")

    direction_guide = pd.DataFrame([
        {
            "Indicator": "ED 4-Hour Performance",
            "General interpretation": "Higher is generally more favourable."
        },
        {
            "Indicator": "Elective Waiting Time",
            "General interpretation": "Lower indicates shorter recorded waits."
        },
        {
            "Indicator": "Vacancy Rate",
            "General interpretation": "Lower indicates fewer recorded vacancies."
        },
        {
            "Indicator": "Doctor/Nurse Density",
            "General interpretation": "Higher indicates greater recorded workforce density."
        },
        {
            "Indicator": "ICU Occupancy",
            "General interpretation": "Contextual; neither extreme is automatically favourable."
        },
        {
            "Indicator": "Beds per 1,000",
            "General interpretation": "Contextual; does not independently establish efficiency."
        },
        {
            "Indicator": "Health Spending",
            "General interpretation": "Contextual; spending alone does not measure efficiency."
        }
    ])

    st.dataframe(
        direction_guide,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# TAB 4: LIMITATIONS
# ==========================================

with limitation_tab:

    st.subheader("Data and Analytical Limitations")

    st.markdown(
        """
        **1. Synthetic data**

        The measurements are simulated. They do not represent
        verified national or regional health-system performance.

        **2. Aggregated observations**

        Data are available at country and regional levels,
        rather than at individual hospital or patient level.

        **3. No real-time operational data**

        The dataset does not provide live staffing,
        admissions, discharges, patient flows or
        available bed counts.

        **4. No direct medical supply-chain variables**

        There are no direct measurements of medical stockouts,
        inventory levels, expired supplies, procurement,
        consumption or supply wastage.

        **5. No direct environmental indicators**

        Energy consumption, water use, emissions and
        medical waste are not directly measured.

        **6. Correlation does not establish causation**

        Associations may reflect other factors, including
        country characteristics, health-system structures
        and the simulated data-generation process.

        **7. Population-weighting limitations**

        Population-weighted regional averages are useful
        approximations, but may not equal officially
        calculated national rates for every indicator.

        **8. Sample-relative benchmarks**

        Country medians and composite index values are
        relative to the included sample. They should not
        be interpreted as clinical targets or universal
        performance standards.

        **9. Composite index limitations**

        The pandemic burden indices depend on indicator
        selection, standardization and equal-weighting
        assumptions. They have not been independently
        validated as measures of resilience.
        """
    )

    st.divider()

    st.subheader("Appropriate Use of OptiHealth 360")

    st.success(
        """
        OptiHealth 360 is designed for exploratory analysis,
        comparative benchmarking, historical trend
        exploration and identification of indicators
        that may warrant further investigation.
        """
    )

    st.warning(
        """
        It should not be used as a substitute for verified
        operational data, clinical judgement, hospital
        capacity assessments or official national statistics.
        """
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "OptiHealth 360 | Methodology & Data | "
    "Synthetic hackathon prototype | 2018–2024"
)