import base64
import requests
import streamlit as st
import streamlit.components.v1 as components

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


def _matbord_knapp_svg(ar_pa: bool) -> str:
    if ar_pa:
        ring_grad_start = "#f2d06b"
        ring_grad_end = "#b58918"
        bg_start = "#f5c431"
        bg_end = "#c98a00"
        lampa_fyll = "#fffbe6"
        glod_fyll = "#ffd000"
        stralar = """
          <line x1="100" y1="24" x2="100" y2="42" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="48" y1="44" x2="61" y2="57" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="152" y1="44" x2="139" y2="57" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="34" y1="92" x2="52" y2="92" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="148" y1="92" x2="166" y2="92" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
        """
        etikett = "PÅ"
    else:
        ring_grad_start = "#d4d7dd"
        ring_grad_end = "#7b818c"
        bg_start = "#3a559f"
        bg_end = "#23366e"
        lampa_fyll = "#eef2ff"
        glod_fyll = "#9aa7c7"
        stralar = ""
        etikett = "AV"

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 200 200">
      <defs>
        <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="{ring_grad_start}"/>
          <stop offset="100%" stop-color="{ring_grad_end}"/>
        </linearGradient>
        <radialGradient id="faceGrad" cx="35%" cy="30%" r="70%">
          <stop offset="0%" stop-color="{bg_start}"/>
          <stop offset="100%" stop-color="{bg_end}"/>
        </radialGradient>
      </defs>
      <circle cx="100" cy="100" r="94" fill="url(#ringGrad)" stroke="#555" stroke-width="2"/>
      <circle cx="100" cy="100" r="82" fill="url(#faceGrad)" stroke="#1b264f" stroke-width="3"/>
      {stralar}
      <path d="M76 96 C76 74, 124 74, 124 96 C124 111, 114 118, 112 128 L88 128 C86 118, 76 111, 76 96 Z"
            fill="{lampa_fyll}" stroke="#1b264f" stroke-width="3.5" stroke-linejoin="round"/>
      <circle cx="100" cy="99" r="10" fill="{glod_fyll}"/>
      <rect x="88" y="132" width="24" height="8" rx="3" fill="#dfe3ea" stroke="#1b264f" stroke-width="2.5"/>
      <rect x="92" y="142" width="16" height="6" rx="2" fill="#9aa0a6"/>
      <text x="100" y="172" text-anchor="middle" font-family="sans-serif"
            font-size="18" font-weight="700" fill="#ffffff">{etikett}</text>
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

if st.query_params.get("toggle") == "1":
    st.query_params.clear()
    try:
        if not ar_pa:
            pa_enhet = enheter.get("pa")
            if not pa_enhet or not pa_enhet.get("id"):
                st.error("Hittade inte 'Lampa matbord på' i Homey Pro.")
                st.stop()
            tryck_knapp(homey_id, homey_token, pa_enhet["id"], pa_enhet["capability"])
            st.session_state.matbord_pa = True
        else:
            av_enhet = enheter.get("av")
            flow_av = st.secrets.get("homey_flow_matbord_av")
            if av_enhet and av_enhet.get("id"):
                tryck_knapp(homey_id, homey_token, av_enhet["id"], av_enhet["capability"])
            elif flow_av:
                trigga_flow(homey_id, homey_token, flow_av)
            else:
                st.warning(
                    "Ingen 'Lampa matbord av' hittades. Lägg till den i Homey eller ange `homey_flow_matbord_av` i secrets."
                )
                st.stop()
            st.session_state.matbord_pa = False
        st.rerun()
    except Exception as exc:
        st.error(f"Kunde inte ändra status: {type(exc).__name__}: {exc}")

kol_knapp, kol_info = st.columns([1, 4], vertical_alignment="center")

with kol_knapp:
    img_src = _matbord_knapp_svg(ar_pa)
    components.html(
        f"""
        <div style="display:flex;justify-content:flex-start;align-items:center;">
          <button
            type="button"
            onclick="window.top.location.search='?toggle=1';"
            style="
              border:none;
              background:transparent;
              padding:0;
              cursor:pointer;
              transition:transform 0.12s ease;
            "
            onmouseover="this.style.transform='scale(1.04)'"
            onmouseout="this.style.transform='scale(1.0)'"
            title="Klicka för att växla Lampa matbord"
          >
            <img src="{img_src}" alt="Lampa matbord" style="width:150px;height:150px;display:block;" />
          </button>
        </div>
        """,
        height=175,
    )

with kol_info:
    st.subheader("Lampa matbord")
    st.write(f"Status: **{'PÅ' if ar_pa else 'AV'}**")
    st.caption("Klicka på den runda knappen för att växla mellan på och av.")
