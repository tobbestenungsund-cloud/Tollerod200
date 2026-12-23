import requests
import streamlit as st

st.set_page_config(page_title="El – Eva o Torbjörn", layout="wide")

st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"] { display: none; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "app_password" in st.secrets:
    st.session_state.setdefault("authenticated", False)
    if not st.session_state.authenticated:
        st.markdown("### Eva o Torbjörn")
        st.title("Logga in")
        pwd = st.text_input("Lösenord", type="password")
        if st.button("Logga in"):
            if pwd == st.secrets["app_password"]:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Fel lösenord.")
        st.stop()

with st.sidebar:
    st.markdown("## Eva o Torbjörn")
    if st.button("Startsida", use_container_width=True):
        st.switch_page("app.py")
    if st.button("Länkar", use_container_width=True):
        st.switch_page("pages/2_lankar.py")


@st.cache_data(ttl=60)
def hamta_tibber_pris(token: str):
    query = """
    {
      viewer {
        homes {
          currentSubscription {
            priceInfo {
              current {
                total
                currency
              }
            }
          }
        }
      }
    }
    """
    resp = requests.post(
        "https://api.tibber.com/v1-beta/gql",
        json={"query": query},
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        timeout=10,
    )
    resp.raise_for_status()
    homes = resp.json().get("data", {}).get("viewer", {}).get("homes", [])
    for home in homes:
        current = (
            ((home.get("currentSubscription") or {}).get("priceInfo") or {}).get("current")
        )
        if current:
            return current["total"], current["currency"]
    return None, None


@st.cache_data(ttl=55)
def hamta_homey_effekt(homey_id: str, token: str):
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    resp.raise_for_status()
    devices = resp.json()
    total_w = 0.0
    for dev in (devices.values() if isinstance(devices, dict) else devices):
        caps = dev.get("capabilitiesObj") or {}
        power = caps.get("measure_power") or {}
        if isinstance(power.get("value"), (int, float)):
            total_w += power["value"]
    return total_w


st.caption("Eva o Torbjörn")
st.title("Tolleröd – Energi & Laddning")
st.write("Välkomna till vår hemsida! Grunden är igång för Homey Pro, Homey Energy Dongle, Zaptec och Tibber.")


@st.fragment(run_every=60)
def visa_energi():
    effekt_text = "Väntar på data"
    effekt_delta = "Homey Energy Dongle"

    if "homey_id" in st.secrets and "homey_token" in st.secrets:
        try:
            total_w = hamta_homey_effekt(st.secrets["homey_id"], st.secrets["homey_token"])
            effekt_text = f"{total_w:.0f} W"
            effekt_delta = "Uppdaterat via Homey"
        except Exception as exc:
            effekt_delta = f"Homey-fel: {type(exc).__name__}"

    pris_text = "Väntar på data"
    pris_delta = "Tibber"

    if "tibber_token" in st.secrets:
        try:
            total, currency = hamta_tibber_pris(st.secrets["tibber_token"])
            if total is not None:
                pris_text = f"{total:.2f} {currency}/kWh"
                pris_delta = "Uppdaterat via Tibber"
        except Exception:
            pris_delta = "Kunde inte hämta Tibber"

    col1, col2, col3 = st.columns(3)
    col1.metric("Husets effekt", effekt_text, effekt_delta)
    col2.metric("Zaptec laddare", "Väntar på data", "Status & effekt")
    col3.metric("Aktuellt elpris", pris_text, pris_delta)


visa_energi()
