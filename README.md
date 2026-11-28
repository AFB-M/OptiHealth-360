# OptiHealth 360
### Capacity & Patient-Flow Intelligence

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://optihealth-360.streamlit.app/)

**Live Application:** https://optihealth-360.streamlit.app/

**GitHub Repository:** https://github.com/AFB-M/OptiHealth-360

**OptiHealth 360** is an exploratory health-system intelligence platform developed for the **10Analytics Global Hackathon 2026**.

The platform examines healthcare workforce availability, health-system capacity and service-delivery performance to help health-system planners and administrators identify potential areas of operational pressure and prioritize further investigation.

---

## The Problem

Health systems face challenges associated with limited workforce availability, capacity constraints, delayed emergency care and growing elective-care waiting times.

These challenges can affect how healthcare resources are utilized and how efficiently services are delivered.

OptiHealth 360 explores relationships between workforce resources and service-performance indicators, providing an analytical environment for comparing health systems, identifying performance patterns and examining potential capacity pressures.

## Target Users

The intended users include:

- Regional health-system planners
- Health administrators
- Clinical service managers
- Healthcare operations managers
- Health policy and planning stakeholders

## Core Features

### 1. Overview
A system-wide overview of key health-performance indicators, historical trends, pandemic-phase comparisons and observations requiring further investigation.

### 2. Capacity & Patient Flow
Exploration of:
- Emergency department 4-hour performance
- Elective-care waiting times
- ICU occupancy
- Hospital beds per 1,000 population

Users can examine country-level and regional indicators across different time periods.

### 3. Workforce Intelligence
Analysis of:
- Doctors per 1,000 population
- Nurses per 1,000 population
- Workforce vacancy rates
- Workforce burnout index
- International recruitment

The module also explores associations between workforce indicators and service-delivery performance through interactive comparisons and correlation analysis.

### 4. Country & Regional Explorer
Comparative analysis of health-system indicators across 32 countries and their constituent regions, including historical trends and population-weighted country estimates.

### 5. Pandemic Resilience
Exploration of acute pandemic shock and persistent post-pandemic deterioration through two equally weighted composite indices:
- Pandemic Shock Burden Index
- Post-Pandemic Residual Burden Index

The module also provides country-level comparisons and pandemic-phase trend analysis.

### 6. Methodology & Data
Documentation of the original datasets, analytical procedures, indicator definitions, statistical methods and limitations.

---

## Dataset Overview

The application uses five interconnected synthetic hackathon datasets.

| Dataset | Records | Variables |
|---|---:|---:|
| Country | 32 | 9 |
| Date | 28 | 9 |
| Health System | 212 | 7 |
| Health Performance | 5,936 | 17 |
| Workforce | 1,484 | 10 |

### Data Coverage

- 32 countries
- 212 health-system regions
- 28 quarterly periods
- 7 annual workforce observations
- 2018–2024

### Derived Analytical Datasets

| Analytical Dataset | Records | Variables |
|---|---:|---:|
| Integrated Performance | 5,936 | 38 |
| Integrated Workforce | 1,484 | 31 |
| Annual Regional | 1,484 | 23 |
| Country-Year | 224 | 24 |
| Country-Quarter | 896 | 25 |
| Global-Quarter | 28 | 18 |
| Country Resilience | 32 | 51 |

---

## Exploratory Data Analysis

The `notebooks/` directory contains the exploratory data analysis notebook used during the development of OptiHealth 360.

The analysis covers:

- Dataset inspection and validation
- Relational integrity and data-quality checks
- Data integration and preprocessing
- Descriptive statistical analysis
- Global and country-level performance trends
- Workforce and service-performance relationships
- Country benchmarking
- Pandemic shock and residual burden analysis
- Composite index construction and sensitivity analysis

The `reports/` directory contains the accompanying EDA report documenting the analytical findings and implications for product development.

---

## Selected Analytical Findings

The exploratory analysis of the synthetic dataset identified several patterns:

1. Nurse and doctor density showed positive associations with emergency department 4-hour performance.
2. Workforce vacancy rates showed a negative association with emergency department performance.
3. Workforce availability and service-performance composite indices demonstrated a strong positive rank correlation.
4. Emergency department performance and elective waiting times remained worse than their pre-pandemic averages in the global post-pandemic comparison.
5. Acute pandemic shock burden did not show a statistically significant association with post-pandemic residual burden across the 32 countries.

These findings are exploratory and describe patterns in the supplied synthetic dataset. They must not be interpreted as evidence of actual national health-system performance or causal relationships.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive web application |
| Pandas | Data processing and transformation |
| NumPy | Numerical computation |
| Plotly | Interactive data visualizations |
| SciPy | Statistical analysis and correlation testing |
| Git & GitHub | Version control and project hosting |
| Streamlit Community Cloud | Application deployment |

---

## Project Structure

```text
OptiHealth-360/
│
├── Overview.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── data/
│   └── raw/
│       ├── country.csv
│       ├── date.csv
│       ├── health_system.csv
│       ├── fact_health_performance.csv
│       └── workforce.csv
│
├── notebooks/
│   └── OptiHealth_360_EDA.ipynb
│
├── reports/
│   └── OptiHealth_360_EDA_Report.docx
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── preprocessing.py
│   ├── analytics.py
│   └── data_service.py
│
└── pages/
    ├── capacity_and_patient_flow.py
    ├── workforce_intelligence.py
    ├── country_and_regional_explorer.py
    ├── pandemic_resilience.py
    └── methodology_and_data.py
```

---

## Local Installation and Setup

### Prerequisites

- Python 3.10 or a compatible version supported by the application dependencies
- Git
- Visual Studio Code or another Python editor

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd OptiHealth-360
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install the dependencies

```bash
pip install -r requirements.txt
```

### 5. Add the datasets

Place the five original CSV files inside:

```text
data/raw/
```

The application expects the original dataset filenames listed in the Dataset Overview section.

### 6. Launch the application

```bash
streamlit run Overview.py
```

The application will open in your default browser.

---

## Analytical Methodology

OptiHealth 360 uses the following analytical approaches:

- Relational data integration and validation
- Quarterly-to-annual regional aggregation
- Population-weighted country-level estimates
- Global quarterly aggregation
- Descriptive statistical analysis
- Pearson and Spearman correlation analysis
- Benjamini–Hochberg false-discovery-rate correction for exploratory multiple comparisons
- Pandemic-phase comparisons
- Z-score standardization and equally weighted composite indices
- Explainable observations based on historical baselines

---

## Limitations and Responsible Use

**Synthetic data**

The healthcare measurements supplied for the hackathon are simulated. Country names, regional structures and associated metadata are used as reference attributes, but the measurements do not represent verified real-world healthcare performance.

**Aggregated observations**

The available observations are at country and regional levels. The dataset does not provide patient-level or individual hospital operational records.

**No real-time monitoring**

The platform does not currently provide live staffing, admissions, discharges, patient flows or available bed counts.

**Medical supply-chain data**

The supplied dataset does not directly measure medical stockouts, inventory levels, expired supplies, procurement, consumption or supply wastage.

**Environmental measurements**

Energy consumption, water usage, emissions and medical waste are not directly measured.

**Statistical interpretation**

Correlations do not establish causation. Country comparisons and sample-relative benchmarks should not be interpreted as universal clinical or operational standards.

**Composite indices**

The pandemic burden indices are exploratory, depend on indicator selection and equal-weighting assumptions, and have not been independently validated as measures of health-system resilience.

OptiHealth 360 is intended for exploratory analysis, comparative benchmarking, historical trend exploration and identification of indicators that may warrant further investigation.

It is not a substitute for verified operational data, clinical judgement, official national statistics or real-time health-system capacity assessments.

---

## Project Status

Functional MVP developed for the 10Analytics Global Hackathon 2026.

Further interface refinement, deployment and presentation preparation are underway.

---

**OptiHealth 360 — Making Health-System Capacity and Performance More Visible.**