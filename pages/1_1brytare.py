import base64
import requests
import streamlit as st

st.set_page_config(page_title="Brytare – Eva o Torbjörn", layout="wide")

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
    if st.button("El – Överblick", use_container_width=True):
        st.switch_page("pages/1_el.py")
    if st.button("Brytare", use_container_width=True):
        st.switch_page("pages/1_1brytare.py")
    if st.button("Sammanställning", use_container_width=True):
        st.switch_page("pages/1_2samman.py")
    if st.button("Länkar", use_container_width=True):
        st.switch_page("2_lankar.py")


def _lampa_bild_data_uri(ar_pa: bool) -> str:
    farg = "#f5b700" if ar_pa else "#9aa0a6"
    glod = "#fff3b0" if ar_pa else "#e8eaed"
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">
      <circle cx="48" cy="40" r="24" fill="{glod}" stroke="{farg}" stroke-width="4"/>
      <path d="M38 56 L58 56 L54 68 L42 68 Z" fill="#5f6368"/>
      <rect x="43" y="71" width="10" height="5" rx="2" fill="#3c4043"/>
      <circle cx="48" cy="40" r="9" fill="{farg}"/>
    </svg>
    """.strip()
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def _homey_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@st.cache_data(ttl=15)
def hamta_enhet(homey_id: str, token: str, malnamn: str = "lampa matbord på") -> dict | None:
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device",
        headers=_homey_headers(token),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    devices = list(data.values()) if isinstance(data, dict) else data
    for dev in devices:
        namn = (dev.get("name") or "").strip()
        if namn.lower() == malnamn.lower():
            caps = dev.get("capabilitiesObj") or {}
            onoff = caps.get("onoff") or {}
            return {
                "id": dev.get("id"),
                "name": namn,
                "onoff": bool(onoff.get("value", False)),
                "capabilities": dev.get("capabilities") or [],
                "driverId": dev.get("driverId"),
            }
    return None


def satt_onoff(homey_id: str, token: str, device_id: str, tillstand: bool) -> None:
    resp = requests.put(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device/{device_id}/capability/onoff",
        headers={**_homey_headers(token), "Content-Type": "application/json"},
        json={"value": tillstand},
        timeout=10,
    )
    resp.raise_for_status()
    hamta_enhet.clear()


st.title("Brytare")

if "homey_id" not in st.secrets or "homey_token" not in st.secrets:
    st.warning("Saknar `homey_id` eller `homey_token` i secrets.")
    st.stop()

homey_id = st.secrets["homey_id"]
homey_token = st.secrets["homey_token"]

try:
    enhet = hamta_enhet(homey_id, homey_token, "Lampa matbord på")
except Exception as exc:
    st.error(f"Kunde inte hämta enhet från Homey Pro: {type(exc).__name__}: {exc}")
    st.stop()

if not enhet or not enhet.get("id"):
    st.warning("Hittade inte 'Lampa matbord på' i Homey Pro.")
    st.stop()

ar_pa = enhet["onoff"]

kol_bild, kol_info = st.columns([1, 4], vertical_alignment="center")

with kol_bild:
    st.image(_lampa_bild_data_uri(ar_pa), width=84)
    if st.button("PÅ / AV", key="toggle_matbord", use_container_width=True):
        try:
            satt_onoff(homey_id, homey_token, enhet["id"], not ar_pa)
            st.rerun()
        except Exception as exc:
            st.error(f"Kunde inte ändra status: {type(exc).__name__}: {exc}")

with kol_info:
    st.subheader(enhet["name"])
    st.write(f"Status: **{'PÅ' if ar_pa else 'AV'}**")

with st.expander("Visa teknisk info om Lampa matbord på"):
    try:
        resp = requests.get(
            f"https://{homey_id}.connect.athom.com/api/manager/devices/device/{enhet['id']}",
            headers=_homey_headers(homey_token),
            timeout=10,
        )
        resp.raise_for_status()
        info = resp.json()
        st.write("**Capabilities:**", info.get("capabilities"))
        st.write("**CapabilitiesObj:**", info.get("capabilitiesObj"))
        st.write("**Driver:**", info.get("driverId"))
    except Exception as exc:
        st.error(f"Kunde inte hämta teknisk info: {type(exc).__name__}: {exc}")
