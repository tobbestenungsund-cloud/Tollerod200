import base64
import requests
import streamlit as st

st.set_page_config(page_title="Brytare – Eva o Torbjörn", layout="wide")

st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"] { display: none; }
    div[data-testid="stImage"] > img {
        cursor: pointer;
        border-radius: 12px;
        padding: 6px;
        border: 1px solid #ddd;
        background: #fafafa;
        transition: transform 0.12s ease, box-shadow 0.12s ease;
    }
    div[data-testid="stImage"] > img:hover {
        transform: scale(1.04);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
    }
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
def hamta_matbord_enheter(homey_id: str, token: str) -> list[dict]:
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device",
        headers=_homey_headers(token),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    devices = list(data.values()) if isinstance(data, dict) else data
    traffar = []
    for dev in devices:
        namn = (dev.get("name") or "").strip()
        if "matbord" in namn.lower():
            caps = dev.get("capabilitiesObj") or {}
            onoff = caps.get("onoff") or {}
            traffar.append(
                {
                    "id": dev.get("id"),
                    "name": namn,
                    "onoff": bool(onoff.get("value", False)),
                    "has_onoff": "onoff" in (dev.get("capabilities") or []) or "onoff" in caps,
                }
            )
    return traffar


def satt_onoff(homey_id: str, token: str, device_id: str, tillstand: bool) -> None:
    resp = requests.put(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device/{device_id}/capability/onoff",
        headers={**_homey_headers(token), "Content-Type": "application/json"},
        json={"value": tillstand},
        timeout=10,
    )
    resp.raise_for_status()
    hamta_matbord_enheter.clear()


st.title("Brytare")

if "homey_id" not in st.secrets or "homey_token" not in st.secrets:
    st.warning("Saknar `homey_id` eller `homey_token` i secrets.")
    st.stop()

homey_id = st.secrets["homey_id"]
homey_token = st.secrets["homey_token"]

try:
    enheter = hamta_matbord_enheter(homey_id, homey_token)
except Exception as exc:
    st.error(f"Kunde inte hämta enheter från Homey Pro: {type(exc).__name__}")
    st.stop()

if not enheter:
    st.info("Hittade ingen enhet med 'matbord' i namnet i Homey Pro.")
    st.stop()

for enhet in enheter:
    if not enhet["has_onoff"] or not enhet["id"]:
        continue

    ar_pa = enhet["onoff"]
    kol_bild, kol_info = st.columns([1, 4], vertical_alignment="center")

    with kol_bild:
        st.image(
            _lampa_bild_data_uri(ar_pa),
            width=84,
            caption="Klicka för På/Av",
        )
        if st.button(
            "Växla",
            key=f"toggle_{enhet['id']}",
            use_container_width=True,
        ):
            try:
                satt_onoff(homey_id, homey_token, enhet["id"], not ar_pa)
                st.rerun()
            except Exception as exc:
                st.error(f"Kunde inte ändra status: {type(exc).__name__}")

    with kol_info:
        st.subheader(enhet["name"])
        status_text = "PÅ" if ar_pa else "AV"
        st.write(f"Status: **{status_text}**")
        k1, k2 = st.columns(2)
        if k1.button("På", key=f"on_{enhet['id']}", use_container_width=True):
            try:
                satt_onoff(homey_id, homey_token, enhet["id"], True)
                st.rerun()
            except Exception as exc:
                st.error(f"Kunde inte slå på: {type(exc).__name__}")
        if k2.button("Av", key=f"off_{enhet['id']}", use_container_width=True):
            try:
                satt_onoff(homey_id, homey_token, enhet["id"], False)
                st.rerun()
            except Exception as exc:
                st.error(f"Kunde inte slå av: {type(exc).__name__}")
