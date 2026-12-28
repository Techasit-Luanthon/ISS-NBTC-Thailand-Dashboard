import streamlit as st
import pandas as pd

from modules.iss_monitor import get_iss_position
from modules.nbtc_data import (
    NBTC_DATASET_API_URL,
    load_nbtc_api_data,
    validate_nbtc_csv,
)
from modules.github_security import (
    GITHUB_REPOSITORY,
    get_github_token,
    load_open_security_alerts,
)

st.set_page_config(page_title="ISS + NBTC Dashboard", page_icon="🛰️", layout="wide")
st.title("🛰️ ISS + NBTC Public Information Dashboard")
st.caption("Educational prototype using public information. Not an official NASA or NBTC service.")

left, right = st.columns(2)

with left:
    st.subheader("International Space Station")
    if st.button("Refresh ISS position"):
        st.cache_data.clear()

    try:
        iss = get_iss_position()
        a, b, c = st.columns(3)
        a.metric("Latitude", f"{iss['latitude']:.4f}°")
        b.metric("Longitude", f"{iss['longitude']:.4f}°")
        c.metric("Altitude", f"{iss['altitude']:.1f} km")
        st.metric("Orbital speed", f"{iss['velocity']:.1f} km/h")
        st.map(pd.DataFrame({"lat": [iss["latitude"]], "lon": [iss["longitude"]]}), zoom=1)
        st.markdown("[View ISS API source](https://api.wheretheiss.at/v1/satellites/25544)")
    except Exception as exc:
        st.warning("Live ISS information is unavailable right now.")
        st.caption(f"Details: {exc}")

with right:
    st.subheader("NBTC public information")
    st.write(
        "Official NBTC quarterly fixed-broadband penetration per household. "
        "This is the latest published quarterly data available, not a real-time feed."
    )
    try:
        nbtc, retrieved_at = load_nbtc_api_data()
        latest = nbtc.iloc[-1]
        st.caption(
            f"Latest available quarter: {latest['Period']} "
            f"({latest['Penetration (%)']:.2f}%). "
            f"Retrieved {retrieved_at:%Y-%m-%d %H:%M UTC}."
        )
        st.line_chart(nbtc.set_index("Period")["Penetration (%)"])
        st.dataframe(nbtc, use_container_width=True, hide_index=True)
    except Exception as exc:
        st.error(f"Could not load official NBTC dataset: {exc}")
        st.caption("Check the source link and try again later; no sample data is shown.")
    st.markdown(
        f"[NBTC dataset and API source]({NBTC_DATASET_API_URL}) · "
        "[NBTC official data catalog](https://datacatalog.nbtc.go.th/)"
    )

st.divider()
st.subheader("Import a public NBTC CSV dataset")
st.write("Required columns: date, topic, value, unit, source_url")
uploaded = st.file_uploader("Choose CSV file", type=["csv"])
if uploaded:
    try:
        imported = pd.read_csv(uploaded)
        valid, message = validate_nbtc_csv(imported)
        if valid:
            st.success("CSV structure validated. Review the source and data before using it.")
            st.dataframe(imported, use_container_width=True)
            st.download_button(
                "Download validated CSV",
                imported.to_csv(index=False).encode("utf-8"),
                file_name="nbtc_public_data.csv",
                mime="text/csv",
            )
        else:
            st.error(message)
    except Exception as exc:
        st.error(f"Could not read CSV: {exc}")

st.caption("Always verify publication date, licence, definitions, and methodology of external datasets.")

st.divider()


@st.fragment(run_every=60)
def github_security_panel():
    st.subheader(f"GitHub Advanced Security findings — {GITHUB_REPOSITORY}")
    st.caption(
        "Local monitoring of open repository findings. These findings do not confirm "
        "an active attack. This is not a Maybank service and does not monitor Maybank systems."
    )

    token = get_github_token()
    if not token:
        st.info(
            "Set the GITHUB_TOKEN environment variable to view this repository's "
            "security findings. The token is read locally and is not displayed."
        )
        return

    st.caption("Refreshes every 60 seconds while this page is open.")
    st.button("Check findings now", key="refresh_github_security")

    findings, errors = load_open_security_alerts(token)

    if errors:
        for source, error in errors.items():
            st.warning(f"{source} findings unavailable: {error}")

    if findings:
        urgent = [
            finding
            for finding in findings
            if finding["Severity"] in {"critical", "high"}
        ]
        if urgent:
            st.error(
                f"{len(urgent)} high/critical security finding(s) need review in GitHub. "
                "This is not confirmation of an attack."
            )
        else:
            st.warning(
                f"{len(findings)} open security finding(s) need review in GitHub. "
                "A finding is not confirmation of an attack."
            )

        current_ids = {finding["ID"] for finding in findings}
        previous_ids = st.session_state.get("github_security_alert_ids")
        if previous_ids is not None and not errors:
            new_ids = current_ids - previous_ids
            if new_ids:
                st.toast(f"{len(new_ids)} new open security finding(s) detected.")
        if not errors:
            st.session_state["github_security_alert_ids"] = current_ids

        frame = pd.DataFrame(findings).drop(columns=["ID"])
        st.dataframe(
            frame,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Alert URL": st.column_config.LinkColumn("Alert URL"),
            },
        )
    elif not errors:
        st.success("No open GitHub Advanced Security findings were returned.")


github_security_panel()
