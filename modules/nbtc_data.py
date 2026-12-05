from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st

NBTC_DATASTORE_API_URL = (
    "https://datacatalog.nbtc.go.th/api/3/action/datastore_search"
)
NBTC_RESOURCE_ID = "8b5a1cad-acb1-41d7-b440-197baa7fc8ad"
NBTC_DATASET_API_URL = (
    f"{NBTC_DATASTORE_API_URL}?resource_id={NBTC_RESOURCE_ID}&limit=1000"
)
NBTC_TIMEOUT_SECONDS = 12
NBTC_CACHE_TTL_SECONDS = 3600
NBTC_API_COLUMNS = {"YEAR", "QUARTER", "VALUE"}


def _parse_nbtc_response(payload):
    if not isinstance(payload, dict) or payload.get("success") is not True:
        error = payload.get("error") if isinstance(payload, dict) else None
        detail = error.get("message") if isinstance(error, dict) else None
        message = (
            f"NBTC CKAN API returned an unsuccessful response: {detail}"
            if detail
            else "NBTC CKAN API returned an unsuccessful response."
        )
        raise ValueError(message)

    result = payload.get("result")
    if not isinstance(result, dict):
        raise ValueError("NBTC CKAN API response is missing its result object.")

    records = result.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("NBTC CKAN API response contains no dataset records.")

    frame = pd.DataFrame(records)
    missing = NBTC_API_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(
            "NBTC CKAN records are missing required fields: "
            + ", ".join(sorted(missing))
        )

    year = pd.to_numeric(frame["YEAR"], errors="coerce")
    quarter = pd.to_numeric(frame["QUARTER"], errors="coerce")
    value = pd.to_numeric(frame["VALUE"], errors="coerce")

    if year.isna().any() or (year % 1 != 0).any():
        raise ValueError("NBTC CKAN 'YEAR' values must be whole numbers.")
    if (
        quarter.isna().any()
        or (quarter % 1 != 0).any()
        or not quarter.between(1, 4).all()
    ):
        raise ValueError("NBTC CKAN 'QUARTER' values must be whole numbers from 1 to 4.")
    if value.isna().any() or not value.between(0, 100).all():
        raise ValueError(
            "NBTC CKAN 'VALUE' values must be numeric percentages from 0 to 100."
        )

    data = pd.DataFrame(
        {
            "Year": year.astype(int),
            "Quarter": quarter.astype(int),
            "Penetration (%)": value.astype(float),
        }
    ).sort_values(["Year", "Quarter"], kind="stable", ignore_index=True)
    data["Period"] = data["Year"].astype(str) + " Q" + data["Quarter"].astype(str)
    return data


@st.cache_data(ttl=NBTC_CACHE_TTL_SECONDS)
def load_nbtc_api_data():
    """Fetch and validate the official quarterly NBTC fixed-broadband series."""
    response = requests.get(
        NBTC_DATASTORE_API_URL,
        params={"resource_id": NBTC_RESOURCE_ID, "limit": 1000},
        timeout=NBTC_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    data = _parse_nbtc_response(response.json())
    return data, datetime.now(timezone.utc)


def validate_nbtc_csv(frame: pd.DataFrame):
    required_columns = {"date", "topic", "value", "unit", "source_url"}
    missing = required_columns.difference(frame.columns)
    if missing:
        return False, "Missing required columns: " + ", ".join(sorted(missing))
    try:
        pd.to_numeric(frame["value"], errors="raise")
    except (ValueError, TypeError):
        return False, "The 'value' column must contain numeric values."
    return True, "CSV structure is valid."
