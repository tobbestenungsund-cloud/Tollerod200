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


def rita_klocktermometer(temp: float | None, min_t: float = 0.0, max_t: float = 35.0):
    if temp is None:
        return "<div style='text-align:center;color:#666;'>Väntar på data</div>"

    t_clamped = max(min_t, min(max_t, temp))
    andel = (t_clamped - min_t) / (max_t - min_t)
    vinkel_deg = -120 + andel * 240  # -120° till +120°

    # Färg efter temperatur
    if temp < 17:
        farg = "#2b7de9"
    elif temp <= 22:
        farg = "#2ecc71"
    else:
        farg = "#e74c3c"

    return f"""
    <div style="text-align:center;font-family:sans-serif;">
      <svg viewBox="0 0 200 140" width="220">
        <!-- Bakgrundsbåge -->
        <path d="M 30 120 A 75 75 0 1 1 170 120"
              fill="none" stroke="#e6e6e6" stroke-width="14" stroke-linecap="round"/>
        <!-- Visare -->
        <g transform="rotate({vinkel_deg:.1f} 100 100)">
          <line x1="100" y1="100" x2="100" y2="38"
                stroke="{farg}" stroke-width="5" stroke-linecap="round"/>
        </g>
        <circle cx="100" cy="100" r="8" fill="#333"/>
        <text x="100" y="132" text-anchor="middle"
              font-size="22" font-weight="bold" fill="#222">{temp:.1f} °C</text>
        <text x="26" y="136" text-anchor="middle" font-size="11" fill="#777">{min_t:.0f}°</text>
        <text x="174" y="136" text-anchor="middle" font-size="11" fill="#777">{max_t:.0f}°</text>
      </svg>
    </div>
    """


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
def hamta_homey_data(homey_id: str, token: str):
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    resp.raise_for_status()
    devices = resp.json()
    total_w = 0.0
    kok_temp = None

    for dev in (devices.values() if isinstance(devices, dict) else devices):
        caps = dev.get("capabilitiesObj") or {}
        power = caps.get("measure_power") or {}
        if isinstance(power.get("value"), (int, float)):
            total_w += power["value"]

        if dev.get("name") == "Temperatur i köket - Temp 3":
            temp = caps.get("measure_temperature") or {}
            if isinstance(temp.get("value"), (int, float)):
                kok_temp = temp["value"]

    return total_w, kok_temp


st.caption("Eva o Torbjörn")
st.title("Tolleröd – Energi & Laddning")
st.write("Välkomna till vår hemsida! Grunden är igång för Homey Pro, Homey Energy Dongle, Zaptec och Tibber.")


@st.fragment(run_every=60)
def visa_energi():
    effekt_text = "Väntar på data"
    effekt_delta = "Homey Energy Dongle"
    kok_temp = None

    if "homey_id" in st.secrets and "homey_token" in st.secrets:
        try:
            total_w, kok_temp = hamta_homey_data(st.secrets["homey_id"], st.secrets["homey_token"])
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

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Husets effekt", effekt_text, effekt_delta)
    col2.metric("Zaptec laddare", "Väntar på data", "Status & effekt")
    col3.metric("Aktuellt elpris", pris_text, pris_delta)
    with col4:
        st.caption("Temp i köket")
        st.markdown(rita_klocktermometer(kok_temp), unsafe_allow_html=True)


visa_energi()
