from pathlib import Path

import pandas as pd
import streamlit as st


DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

DATA_FILES = {
    "country": "country.csv",
    "date": "date.csv",
    "health_system": "health_system.csv",
    "health_performance": "fact_health_performance.csv",
    "workforce": "workforce.csv",
}


@st.cache_data
def load_datasets():

    datasets = {}
    missing_files = []
    load_errors = []

    for name, filename in DATA_FILES.items():

        file_path = DATA_DIR / filename

        if not file_path.exists():
            missing_files.append(filename)
            continue

        try:
            datasets[name] = pd.read_csv(file_path)

        except Exception as error:
            load_errors.append(f"{filename}: {error}")

    return datasets, missing_files, load_errors