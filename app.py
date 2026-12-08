import streamlit as st
import pandas as pd
from textwrap import dedent

from modules.iss_monitor import get_iss_position
from modules.nbtc_data import (
    NBTC_DATASET_API_URL,
    load_nbtc_api_data,
    validate_nbtc_csv,
)
from modules.seven_g_simulator import SevenGSimulatorClient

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
st.subheader("Thailand 7G Readiness Concept")
st.caption(
    "Educational concept only: 7G is not yet an internationally standardized mobile "
    "generation, and this section does not represent an official NBTC position."
)

concept_col, role_col = st.columns(2)
with concept_col:
    st.markdown("**Potential research directions**")
    st.write(
        "- Terahertz and new-spectrum research\n"
        "- AI-native radio networks and network operations\n"
        "- Integrated communications and sensing\n"
        "- Secure satellite and terrestrial connectivity\n"
        "- Sustainability, energy efficiency, and affordability"
    )

with role_col:
    st.markdown("**Relevant NBTC responsibilities**")
    st.write(
        "- Spectrum policy, planning, allocation, and licensing\n"
        "- Technical and service-quality standards\n"
        "- Network and infrastructure oversight\n"
        "- Consumer protection and public-interest reporting\n"
        "- Coordination with international standards bodies"
    )

st.info(
    "Recommended focus for Thailand: build evidence through 6G research, standards "
    "participation, spectrum studies, rural coverage pilots, cybersecurity, and "
    "interoperability testing before any 7G implementation commitment."
)

st.markdown("**Live 7G simulator connection**")
st.caption(
    "Source: [Techasit232000/7G_sim](https://github.com/Techasit232000/7G_sim). "
    "Set `SEVEN_G_SIM_URL` to a public simulator endpoint when deploying."
)
simulator_url = st.text_input(
    "Simulator base URL",
    value=SevenGSimulatorClient().base_url,
    key="seven_g_simulator_url",
)

cell_id = st.text_input("Cell ID", value="bangkok-01", key="seven_g_cell_id")
ue_id = st.text_input("UE ID", value="ue-001", key="seven_g_ue_id")
action_col, status_col = st.columns(2)
with action_col:
    if st.button("Create cell and attach UE"):
        if not cell_id.strip() or not ue_id.strip():
            st.error("Cell ID and UE ID are required.")
        else:
            try:
                client = SevenGSimulatorClient(simulator_url)
                client.create_cell(cell_id.strip())
                client.attach_ue(cell_id.strip(), ue_id.strip())
                st.success(f"Connected UE {ue_id.strip()} to cell {cell_id.strip()}.")
            except Exception as exc:
                st.error(f"Could not control the simulator: {exc}")

with status_col:
    if st.button("Refresh simulator status"):
        try:
            status = SevenGSimulatorClient(simulator_url).status()
            st.json(status)
        except Exception as exc:
            st.error(f"Could not read the simulator: {exc}")

brief = dedent(
    """\
    # Thailand 7G Readiness Concept

    ## Status
    7G is not yet an internationally standardized mobile generation. This document is an
    educational concept and does not represent an official NBTC position.

    ## Potential research directions
    - Terahertz and new-spectrum research
    - AI-native radio networks and network operations
    - Integrated communications and sensing
    - Secure satellite and terrestrial connectivity
    - Sustainability, energy efficiency, and affordability

    ## Relevant NBTC responsibilities
    - Spectrum policy, planning, allocation, and licensing
    - Technical and service-quality standards
    - Network and infrastructure oversight
    - Consumer protection and public-interest reporting
    - Coordination with international standards bodies

    ## Recommended evidence-building steps
    1. Strengthen 6G research, standards participation, and spectrum studies.
    2. Develop rural coverage and satellite-terrestrial connectivity pilots.
    3. Test cybersecurity, privacy, energy use, resilience, and interoperability.
    4. Publish measurable service-quality and affordability criteria.
    5. Reassess 7G terminology and deployment feasibility only after international standardization.

    ## Publication status
    Educational prototype. Verify all technical, regulatory, and policy statements with NBTC
    and the relevant standards organizations before submission or reuse.
    """
)
st.download_button(
    "Download 7G readiness brief",
    brief.encode("utf-8"),
    file_name="thailand_7g_readiness_concept.md",
    mime="text/markdown",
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
