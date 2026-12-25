import hashlib
import hmac
import json
import math
import time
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


def _punkt_pa_cirkel(cx: float, cy: float, r: float, vinkel_deg: float):
    rad = math.radians(vinkel_deg - 90)
    return cx + r * math.cos(rad), cy + r * math.sin(rad)


def _bag_path(cx: float, cy: float, r: float, start_deg: float, end_deg: float):
    x1, y1 = _punkt_pa_cirkel(cx, cy, r, start_deg)
    x2, y2 = _punkt_pa_cirkel(cx, cy, r, end_deg)
    large_arc = 1 if abs(end_deg - start_deg) > 180 else 0
    sweep = 1 if end_deg >= start_deg else 0
    return f"M {x1:.1f} {y1:.1f} A {r} {r} 0 {large_arc} {sweep} {x2:.1f} {y2:.1f}"


def rita_klocktermometer(temp: float | None, min_t: float = 0.0, max_t: float = 35.0):
    if temp is None:
        return "<div style='text-align:center;color:#666;'>Väntar på data</div>"

    cx, cy, r = 110.0, 110.0, 76.0
    start_deg, end_deg = -120.0, 120.0

    def temp_till_vinkel(t: float):
        t_clamped = max(min_t, min(max_t, t))
        andel = (t_clamped - min_t) / (max_t - min_t)
        return start_deg + andel * (end_deg - start_deg)

    vinkel_bla = temp_till_vinkel(17.0)
    vinkel_gron = temp_till_vinkel(24.0)
    vinkel_visare = temp_till_vinkel(temp)

    if temp < 17:
        farg = "#2b7de9"
    elif temp <= 24:
        farg = "#2ecc71"
    else:
        farg = "#e74c3c"

    streck_svg = []
    for t in range(int(min_t), int(max_t) + 1):
        v = temp_till_vinkel(float(t))
        ar_huvud = (t % 5 == 0)
        y_yttre = r
        y_inre = r - (12 if ar_huvud else 6)
        x1, y1 = _punkt_pa_cirkel(cx, cy, y_inre, v)
        x2, y2 = _punkt_pa_cirkel(cx, cy, y_yttre, v)
        tjocklek = 2.2 if ar_huvud else 1.1
        streck_svg.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="#555" stroke-width="{tjocklek}"/>'
        )
        if ar_huvud:
            tx, ty = _punkt_pa_cirkel(cx, cy, r - 24, v)
            streck_svg.append(
                f'<text x="{tx:.1f}" y="{ty + 3:.1f}" text-anchor="middle" '
                f'font-size="9.5" fill="#444">{t}</text>'
            )

    return f"""
    <div style="text-align:center;font-family:sans-serif;">
      <svg viewBox="0 0 220 175" width="230">
        <path d="{_bag_path(cx, cy, r, start_deg, vinkel_bla)}"
              fill="none" stroke="#2b7de9" stroke-width="11" stroke-linecap="butt"/>
        <path d="{_bag_path(cx, cy, r, vinkel_bla, vinkel_gron)}"
              fill="none" stroke="#2ecc71" stroke-width="11" stroke-linecap="butt"/>
        <path d="{_bag_path(cx, cy, r, vinkel_gron, end_deg)}"
              fill="none" stroke="#e74c3c" stroke-width="11" stroke-linecap="butt"/>
        {"".join(streck_svg)}
        <g transform="rotate({vinkel_visare:.1f} {cx} {cy})">
          <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r + 14}"
                stroke="{farg}" stroke-width="4.5" stroke-linecap="round"/>
        </g>
        <circle cx="{cx}" cy="{cy}" r="7.5" fill="#222"/>
        <text x="{cx}" y="162" text-anchor="middle"
              font-size="22" font-weight="bold" fill="{farg}">{temp:.1f} °C</text>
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


@st.cache_data(ttl=300)
def hamta_smhi_vader(lat: float = 57.90, lon: float = 12.06):
    url = (
        f"https://opendata-download-metfcst.smhi.se/api/category/pmp3g/version/2/"
        f"geotype/point/lon/{lon:.6f}/lat/{lat:.6f}/data.json"
    )
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    serie = (resp.json().get("timeSeries") or [])
    if not serie:
        return None, None, None
    params = {p["name"]: p["values"][0] for p in (serie[0].get("parameters") or []) if p.get("values")}
    temp = params.get("t")
    vind = params.get("ws")
    symbol = int(params["Wsymb2"]) if params.get("Wsymb2") is not None else None
    beskrivning = {
        1: "Klart", 2: "Mest klart", 3: "Växlande molnighet", 4: "Halvklart",
        5: "Molnigt", 6: "Mulet", 7: "Dimma", 8: "Lätta regnskurar",
        9: "Regnskurar", 10: "Kraftiga regnskurar", 11: "Åskväder",
        12: "Lätta snöbyar", 13: "Snöbyar", 14: "Kraftiga snöbyar",
        15: "Lätt regn", 16: "Regn", 17: "Kraftigt regn", 18: "Snöfall",
        21: "Snöfall", 24: "Snöfall", 25: "Regnskurar", 26: "Regnskurar",
    }.get(symbol, "SMHI")
    return temp, vind, beskrivning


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
    temperaturer = {
        "kok": None,
        "sovrum": None,
        "kallare": None,
        "stugan": None,
    }
    smhi_temp = None
    smhi_text = None

    namn_mapp = {
        "Temperatur i köket - Temp 3": "kok",
        "Temperatur sovrum - Sonoff": "sovrum",
        "Temperatur i källaren": "kallare",
        "Temperatur i stugan": "stugan",
    }

    for dev in (devices.values() if isinstance(devices, dict) else devices):
        caps = dev.get("capabilitiesObj") or {}
        power = caps.get("measure_power") or {}
        if isinstance(power.get("value"), (int, float)):
            total_w += power["value"]

        nyckel = namn_mapp.get(dev.get("name"))
        if nyckel:
            temp = caps.get("measure_temperature") or {}
            if isinstance(temp.get("value"), (int, float)):
                temperaturer[nyckel] = temp["value"]

        if "smhi" in (dev.get("name") or "").lower():
            temp = caps.get("measure_temperature") or {}
            if isinstance(temp.get("value"), (int, float)):
                smhi_temp = temp["value"]
                smhi_text = "Homey SMHI"

    return total_w, temperaturer, smhi_temp, smhi_text


def _tuya_sign(access_id, secret, method, path, body="", token=""):
    t = str(int(time.time() * 1000))
    content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    string_to_sign = f"{method}\n{content_hash}\n\n{path}"
    payload = access_id + token + t + string_to_sign
    sign = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest().upper()
    return t, sign


def hamta_tuya_token():
    aid = st.secrets["tuya_access_id"]
    sec = st.secrets["tuya_access_secret"]
    ep = st.secrets["tuya_endpoint"].rstrip("/")
    path = "/v1.0/token?grant_type=1"
    t, sign = _tuya_sign(aid, sec, "GET", path)
    r = requests.get(
        ep + path,
        headers={"client_id": aid, "sign": sign, "t": t, "sign_method": "HMAC-SHA256"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()["result"]["access_token"]


def styr_tuya_enhet(device_id: str, paa: bool):
    aid = st.secrets["tuya_access_id"]
    sec = st.secrets["tuya_access_secret"]
    ep = st.secrets["tuya_endpoint"].rstrip("/")
    token = hamta_tuya_token()
    path = f"/v1.0/iot-03/devices/{device_id}/commands"
    body = json.dumps({"commands": [{"code": "switch_1", "value": paa}]})
    t, sign = _tuya_sign(aid, sec, "POST", path, body, token)
    r = requests.post(
        ep + path,
        data=body,
        headers={
            "client_id": aid,
            "access_token": token,
            "sign": sign,
            "t": t,
            "sign_method": "HMAC-SHA256",
            "Content-Type": "application/json",
        },
        timeout=10,
    )
    r.raise_for_status()
    return r.json()


st.caption("Eva o Torbjörn")
st.title("Tolleröd – Energi & Laddning")
st.write("Välkomna till vår hemsida! Grunden är igång för Homey Pro, Homey Energy Dongle, Zaptec och Tibber.")


@st.fragment(run_every=60)
def visa_energi():
    effekt_text = "Väntar på data"
    effekt_delta = "Homey Energy Dongle"
    temperaturer = {"kok": None, "sovrum": None, "kallare": None, "stugan": None}
    smhi_temp = None
    smhi_delta = "SMHI weather"

    if "homey_id" in st.secrets and "homey_token" in st.secrets:
        try:
            total_w, temperaturer, homey_smhi_temp, homey_smhi_text = hamta_homey_data(
                st.secrets["homey_id"], st.secrets["homey_token"]
            )
            effekt_text = f"{total_w:.0f} W"
            effekt_delta = "Uppdaterat via Homey"
            if homey_smhi_temp is not None:
                smhi_temp = homey_smhi_temp
                smhi_delta = homey_smhi_text
        except Exception as exc:
            effekt_delta = f"Homey-fel: {type(exc).__name__}"

    if smhi_temp is None:
        try:
            t_smhi, vind_smhi, beskrivning = hamta_smhi_vader()
            if t_smhi is not None:
                smhi_temp = t_smhi
                smhi_delta = f"{beskrivning} · {vind_smhi:.1f} m/s" if vind_smhi is not None else beskrivning
        except Exception:
            smhi_delta = "Kunde inte hämta SMHI"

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
    col4.metric(
        "SMHI väder",
        f"{smhi_temp:.1f} °C" if smhi_temp is not None else "Väntar på data",
        smhi_delta,
    )

    st.divider()

    t1, t2, t3, t4 = st.columns(4)
    with t1:
        st.caption("Temp i köket")
        st.markdown(rita_klocktermometer(temperaturer["kok"]), unsafe_allow_html=True)
    with t2:
        st.caption("Sovrum")
        st.markdown(rita_klocktermometer(temperaturer["sovrum"]), unsafe_allow_html=True)
    with t3:
        st.caption("Källaren")
        st.markdown(rita_klocktermometer(temperaturer["kallare"]), unsafe_allow_html=True)
    with t4:
        st.caption("Stugan")
        st.markdown(rita_klocktermometer(temperaturer["stugan"]), unsafe_allow_html=True)


visa_energi()

st.divider()
st.subheader("Tuya – Brytare")

tuya_enheter = [
    {"namn": "inne tollerod", "id": "bf7e8c7a271e7fb013f3pg"},
    {"namn": "Murbelysning", "id": "bfe55fxfyqerwvax"},
]

for enhet in tuya_enheter:
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        st.write(f"**{enhet['namn']}**")
    with c2:
        if st.button("PÅ", key=f"on_{enhet['id']}", use_container_width=True):
            try:
                res = styr_tuya_enhet(enhet["id"], True)
                st.success(f"{enhet['namn']} PÅ: {res.get('success')}")
            except Exception as e:
                st.error(f"Fel: {e}")
    with c3:
        if st.button("AV", key=f"off_{enhet['id']}", use_container_width=True):
            try:
                res = styr_tuya_enhet(enhet["id"], False)
                st.success(f"{enhet['namn']} AV: {res.get('success')}")
            except Exception as e:
                st.error(f"Fel: {e}")
