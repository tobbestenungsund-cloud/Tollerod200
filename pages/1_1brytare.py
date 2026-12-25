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
def hamta_matbord_enheter(homey_id: str, token: str) -> dict[str, dict]:
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device",
        headers=_homey_headers(token),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    devices = list(data.values()) if isinstance(data, dict) else data
    resultat = {}
    for dev in devices:
        namn = (dev.get("name") or "").strip().lower()
        caps = dev.get("capabilities") or []
        cap_val = "button.command_0" if "button.command_0" in caps else (caps[0] if caps else "onoff")
        if namn == "lampa matbord på":
            resultat["pa"] = {"id": dev.get("id"), "name": dev.get("name"), "capability": cap_val}
        elif namn == "lampa matbord av":
            resultat["av"] = {"id": dev.get("id"), "name": dev.get("name"), "capability": cap_val}
    return resultat


def tryck_knapp(homey_id: str, token: str, device_id: str, capability: str) -> None:
    resp = requests.put(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device/{device_id}/capability/{capability}",
        headers={**_homey_headers(token), "Content-Type": "application/json"},
        json={"value": True},
        timeout=10,
    )
    resp.raise_for_status()


def trigga_flow(homey_id: str, token: str, flow_id: str) -> None:
    resp = requests.post(
        f"https://{homey_id}.connect.athom.com/api/manager/flow/flow/{flow_id}/trigger",
        headers={**_homey_headers(token), "Content-Type": "application/json"},
        timeout=10,
    )
    resp.raise_for_status()


st.title("Brytare")

if "homey_id" not in st.secrets or "homey_token" not in st.secrets:
    st.warning("Saknar `homey_id` eller `homey_token` i secrets.")
    st.stop()

homey_id = st.secrets["homey_id"]
homey_token = st.secrets["homey_token"]

try:
    enheter = hamta_matbord_enheter(homey_id, homey_token)
except Exception as exc:
    st.error(f"Kunde inte hämta enheter från Homey Pro: {type(exc).__name__}: {exc}")
    st.stop()

st.session_state.setdefault("matbord_pa", False)
ar_pa = st.session_state.matbord_pa

kol_pa, kol_av, kol_status = st.columns([1, 1, 3], vertical_alignment="center")

with kol_pa:
    st.image(_lampa_bild_data_uri(True), width=84)
    if st.button("Sätt PÅ", key="btn_matbord_pa", use_container_width=True):
        pa_enhet = enheter.get("pa")
        if not pa_enhet or not pa_enhet.get("id"):
            st.error("Hittade inte 'Lampa matbord på' i Homey Pro.")
        else:
            try:
                tryck_knapp(homey_id, homey_token, pa_enhet["id"], pa_enhet["capability"])
                st.session_state.matbord_pa = True
                st.rerun()
            except Exception as exc:
                st.error(f"Kunde inte slå på: {type(exc).__name__}: {exc}")

with kol_av:
    st.image(_lampa_bild_data_uri(False), width=84)
    if st.button("Slå AV", key="btn_matbord_av", use_container_width=True):
        av_enhet = enheter.get("av")
        flow_av = st.secrets.get("homey_flow_matbord_av")
        try:
            if av_enhet and av_enhet.get("id"):
                tryck_knapp(homey_id, homey_token, av_enhet["id"], av_enhet["capability"])
            elif flow_av:
                trigga_flow(homey_id, homey_token, flow_av)
            else:
                st.warning("Ingen 'Lampa matbord av' hittades. Lägg till den i Homey eller ange `homey_flow_matbord_av` i secrets.")
                st.stop()
            st.session_state.matbord_pa = False
            st.rerun()
        except Exception as exc:
            st.error(f"Kunde inte slå av: {type(exc).__name__}: {exc}")

with kol_status:
    st.subheader("Matbord")
    st.write(f"Senaste läge: **{'PÅ' if ar_pa else 'AV'}**")
