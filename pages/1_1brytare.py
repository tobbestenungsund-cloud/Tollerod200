import base64
import hashlib
import hmac
import json
import time
import requests
import streamlit as st

st.set_page_config(page_title="Brytare – Eva o Torbjörn", layout="wide")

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
        st.switch_page("pages/2_lankar.py")

BRYTARE = [
    {
        "rum": "Kök",
        "nyckel": "matbord",
        "etikett": "Matbord",
        "pa_namn": "lampa matbord på",
        "pa_kandidater": ["lampa matbord på", "matbord på", "matbord"],
        "av_namn": "lampa matbord av",
        "av_kandidater": ["lampa matbord av", "matbord av"],
        "flow_av_secret": "homey_flow_matbord_av",
        "toggle_fallback": False,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Kök",
        "nyckel": "diskbank",
        "etikett": "Diskbänk",
        "pa_namn": "lampa diskbänk på",
        "pa_kandidater": ["lampa diskbänk på", "diskbänk på", "diskbank på", "diskbänk"],
        "av_namn": "lampa diskbänk av",
        "av_kandidater": ["lampa diskbänk av", "diskbänk av", "diskbank av"],
        "flow_av_secret": "homey_flow_diskbank_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Kök",
        "nyckel": "spis",
        "etikett": "Spis",
        "pa_namn": "lampa spis på",
        "pa_kandidater": ["lampa spis på", "spis på", "spis"],
        "av_namn": "lampa spis av",
        "av_kandidater": ["lampa spis av", "spis av"],
        "flow_av_secret": "homey_flow_spis_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Vardagsrum",
        "nyckel": "taklampa_vardagsrum",
        "etikett": "Vardagsrum",
        "pa_namn": "taklampa vardagsrum på",
        "pa_kandidater": [
            "taklampa vardagsrum på",
            "lampa vardagsrum på",
            "vardagsrum på",
            "taklampa vardagsrum",
            "vardagsrum",
        ],
        "av_namn": "taklampa vardagsrum av",
        "av_kandidater": [
            "taklampa vardagsrum av",
            "lampa vardagsrum av",
            "vardagsrum av",
        ],
        "flow_av_secret": "homey_flow_taklampa_vardagsrum_av",
        "toggle_fallback": True,
        "har_dimmer": True,
        "typ": "homey",
    },
    {
        "rum": "Sovrum",
        "nyckel": "sovrum_kladkammaren",
        "etikett": "Klädkammaren",
        "pa_namn": "klädkammaren",
        "pa_kandidater": ["klädkammaren", "kladkammaren", "taklampa sovrum", "taklampa sovrummet"],
        "av_namn": "klädkammaren av",
        "av_kandidater": ["klädkammaren av", "taklampa av"],
        "flow_av_secret": "homey_flow_sovrum_taklampa_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Sovrum",
        "nyckel": "sovrum_taklampan",
        "etikett": "Taklampan",
        "pa_namn": "taklampa",
        "pa_kandidater": ["taklampa", "taklampan", "taklampa klädkammare", "taklampa klädkammaren"],
        "av_namn": "taklampa av",
        "av_kandidater": ["taklampa av", "taklampan av"],
        "flow_av_secret": "homey_flow_sovrum_taklampan_av",
        "toggle_fallback": True,
        "har_dimmer": True,
        "foredra_dimmer": True,
        "typ": "homey",
    },
    {
        "rum": "Sovrum",
        "nyckel": "sovrum_vaxtlampa",
        "etikett": "Växtlampa",
        "pa_namn": "växtlampan - nexa 1",
        "pa_kandidater": ["växtlampan - nexa 1", "vaxtlampan - nexa 1", "växtlampa", "nexa 1"],
        "av_namn": "växtlampan - nexa 1 av",
        "av_kandidater": ["växtlampan - nexa 1 av"],
        "flow_av_secret": "homey_flow_sovrum_vaxtlampa_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Sovrum",
        "nyckel": "sovrum_vagglampa",
        "etikett": "Vägglampa",
        "pa_namn": "vägglampa - nexa 6",
        "pa_kandidater": ["vägglampa - nexa 6", "vagglampa - nexa 6", "vägglampa", "nexa 6"],
        "av_namn": "vägglampa - nexa 6 av",
        "av_kandidater": ["vägglampa - nexa 6 av"],
        "flow_av_secret": "homey_flow_sovrum_vagglampa_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Utomhus",
        "nyckel": "trappa",
        "etikett": "Trappa",
        "pa_namn": "lampa trappa på",
        "pa_kandidater": ["lampa trappa på", "trappa på", "trappa"],
        "av_namn": "lampa trappa av",
        "av_kandidater": ["lampa trappa av", "trappa av"],
        "flow_av_secret": "homey_flow_trappa_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
    {
        "rum": "Utomhus",
        "nyckel": "murbelysning",
        "etikett": "Murbelysning",
        "tuya_device_id_secret": "tuya_mur_device_id",
        "tuya_default_device_id": "bfe55fxfyqerwvax",
        "har_dimmer": False,
        "typ": "tuya",
    },
    {
        "rum": "Utomhus",
        "nyckel": "altan",
        "etikett": "Altan",
        "pa_namn": "lamporna vid altanen",
        "pa_kandidater": [
            "lamporna vid altanen",
            "lampa altan på",
            "altan på",
            "altan",
            "altanbelysning",
            "lampor altan",
        ],
        "av_namn": "lampa altan av",
        "av_kandidater": ["lampa altan av", "altan av"],
        "flow_av_secret": "homey_flow_altan_av",
        "toggle_fallback": True,
        "har_dimmer": False,
        "typ": "homey",
    },
]


def _knapp_data_uri(ar_pa: bool, etikett: str) -> str:
    if ar_pa:
        ring_grad_start = "#f2d06b"
        ring_grad_end = "#b58918"
        bg_start = "#f5c431"
        bg_end = "#c98a00"
        lampa_fyll = "#fffbe6"
        glod_fyll = "#ffd000"
        stralar = """
          <line x1="100" y1="20" x2="100" y2="36" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="52" y1="38" x2="64" y2="50" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="148" y1="38" x2="136" y2="50" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="38" y1="84" x2="54" y2="84" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
          <line x1="146" y1="84" x2="162" y2="84" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
        """
    else:
        ring_grad_start = "#d4d7dd"
        ring_grad_end = "#7b818c"
        bg_start = "#3a559f"
        bg_end = "#23366e"
        lampa_fyll = "#eef2ff"
        glod_fyll = "#9aa7c7"
        stralar = ""

    font_size = "15" if len(etikett) > 10 else ("16" if len(etikett) > 9 else "20")

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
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
      <path d="M77 84 C77 62, 123 62, 123 84 C123 99, 113 106, 111 116 L89 116 C87 106, 77 99, 77 84 Z"
            fill="{lampa_fyll}" stroke="#1b264f" stroke-width="3.5" stroke-linejoin="round"/>
      <circle cx="100" cy="87" r="9" fill="{glod_fyll}"/>
      <rect x="88" y="120" width="24" height="8" rx="3" fill="#dfe3ea" stroke="#1b264f" stroke-width="2.5"/>
      <rect x="92" y="130" width="16" height="6" rx="2" fill="#9aa0a6"/>
      <text x="100" y="160" text-anchor="middle" font-family="sans-serif"
            font-size="{font_size}" font-weight="700" fill="#ffffff">{etikett}</text>
    </svg>
    """.strip()
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


# --- Homey-hjälpfunktioner ---
def _homey_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@st.cache_data(ttl=15)
def hamta_alla_enheter(homey_id: str, token: str) -> tuple[dict[str, dict], list[dict]]:
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device",
        headers=_homey_headers(token),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    devices = list(data.values()) if isinstance(data, dict) else data
    resultat = {}
    lista = []
    for dev in devices:
        namn = (dev.get("name") or "").strip().lower()
        caps = dev.get("capabilities") or []
        if "onoff" in caps:
            cap_val = "onoff"
        elif "button.command_0" in caps:
            cap_val = "button.command_0"
        else:
            cap_val = caps[0] if caps else "onoff"
        caps_obj = dev.get("capabilitiesObj") or {}
        dim_val = caps_obj.get("dim", {}).get("value")
        onoff_val = caps_obj.get("onoff", {}).get("value") if "onoff" in caps else None
        post = {
            "id": dev.get("id"),
            "name": dev.get("name"),
            "name_lower": namn,
            "zone": dev.get("zone", ""),
            "capability": cap_val,
            "has_dim": "dim" in caps,
            "dim": dim_val,
            "onoff": onoff_val,
        }
        lista.append(post)
        if namn:
            resultat[namn] = post
    return resultat, lista


@st.cache_data(ttl=30)
def hamta_alla_flows(homey_id: str, token: str) -> list[dict]:
    resp = requests.get(
        f"https://{homey_id}.connect.athom.com/api/manager/flow/flow",
        headers=_homey_headers(token),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    flows = list(data.values()) if isinstance(data, dict) else data
    resultat = []
    for fl in flows:
        resultat.append(
            {
                "id": fl.get("id", ""),
                "name": fl.get("name", ""),
                "enabled": fl.get("enabled", True),
            }
        )
    resultat.sort(key=lambda item: (item["name"] or "").lower())
    return resultat


def _hitta_enhet(
    alla_enheter: dict[str, dict],
    alla_enheter_lista: list[dict],
    brytare: dict,
    *kandidater: str,
) -> dict | None:
    dev_id = brytare.get("device_id")
    if dev_id:
        for post in alla_enheter_lista:
            if post.get("id") == dev_id:
                return post

    kandidater_lower = [k.strip().lower() for k in kandidater if k]
    if brytare.get("foredra_dimmer"):
        for post in alla_enheter_lista:
            if post.get("name_lower") in kandidater_lower and post.get("has_dim"):
                return post

    for namn in kandidater_lower:
        if namn in alla_enheter:
            return alla_enheter[namn]
    return None


def _liknande_namn(alla_enheter_lista: list[dict], sokord: str) -> list[str]:
    nyckelord = [ord_ for ord_ in sokord.lower().split() if ord_ not in {"lampa", "taklampa", "på", "av"}]
    if not nyckelord:
        return []
    traffar = []
    for post in alla_enheter_lista:
        namn = post.get("name_lower") or ""
        if any(ord_ in namn for ord_ in nyckelord):
            dim_tag = " [dim]" if post.get("has_dim") else ""
            traffar.append(f"{namn}{dim_tag} ({post.get('id')})")
    return sorted(traffar)


def satt_capability(homey_id: str, token: str, device_id: str, capability: str, value) -> None:
    resp = requests.put(
        f"https://{homey_id}.connect.athom.com/api/manager/devices/device/{device_id}/capability/{capability}",
        headers={**_homey_headers(token), "Content-Type": "application/json"},
        json={"value": value},
        timeout=10,
    )
    resp.raise_for_status()


def tryck_knapp(homey_id: str, token: str, device_id: str, capability: str, value: bool = True) -> None:
    satt_capability(homey_id, token, device_id, capability, value)


def trigga_flow(homey_id: str, token: str, flow_id: str) -> None:
    resp = requests.post(
        f"https://{homey_id}.connect.athom.com/api/manager/flow/flow/{flow_id}/trigger",
        headers={**_homey_headers(token), "Content-Type": "application/json"},
        timeout=10,
    )
    resp.raise_for_status()


# --- Tuya Cloud-hjälpfunktioner ---
def _tuya_base_url(region: str) -> str:
    region_map = {
        "eu": "https://openapi.tuyaeu.com",
        "us": "https://openapi.tuyaus.com",
        "cn": "https://openapi.tuyacn.com",
        "in": "https://openapi.tuyain.com",
    }
    return region_map.get(region.lower(), "https://openapi.tuyaeu.com")


def _tuya_sign(
    access_id: str,
    access_secret: str,
    method: str,
    path: str,
    body: str = "",
    access_token: str = "",
) -> tuple[str, str]:
    t = str(int(time.time() * 1000))
    content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    string_to_sign = f"{method}\n{content_hash}\n\n{path}"
    sign_str = f"{access_id}{access_token}{t}{string_to_sign}"
    sign = hmac.new(
        access_secret.encode("utf-8"),
        sign_str.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest().upper()
    return sign, t


def tuya_get_token(access_id: str, access_secret: str, region: str) -> str:
    path = "/v1.0/token?grant_type=1"
    sign, t = _tuya_sign(access_id, access_secret, "GET", path)
    headers = {
        "client_id": access_id,
        "sign": sign,
        "t": t,
        "sign_method": "HMAC-SHA256",
    }
    resp = requests.get(f"{_tuya_base_url(region)}{path}", headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"Tuya token-fel: {data.get('msg', data)}")
    return data["result"]["access_token"]


@st.cache_data(ttl=15)
def tuya_hamta_status(
    access_id: str,
    access_secret: str,
    region: str,
    device_id: str,
    switch_code: str = "switch_1",
) -> bool | None:
    token = tuya_get_token(access_id, access_secret, region)
    path = f"/v1.0/iot-03/devices/{device_id}/status"
    sign, t = _tuya_sign(access_id, access_secret, "GET", path, access_token=token)
    headers = {
        "client_id": access_id,
        "access_token": token,
        "sign": sign,
        "t": t,
        "sign_method": "HMAC-SHA256",
    }
    resp = requests.get(f"{_tuya_base_url(region)}{path}", headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        return None
    for item in data.get("result") or []:
        if item.get("code") == switch_code:
            return bool(item.get("value"))
    return None


def tuya_styr_enhet(
    access_id: str,
    access_secret: str,
    region: str,
    device_id: str,
    pa: bool,
    switch_code: str = "switch_1",
) -> None:
    token = tuya_get_token(access_id, access_secret, region)
    path = f"/v1.0/iot-03/devices/{device_id}/commands"
    payload = {"commands": [{"code": switch_code, "value": pa}]}
    body = json.dumps(payload, separators=(",", ":"))
    sign, t = _tuya_sign(access_id, access_secret, "POST", path, body=body, access_token=token)
    headers = {
        "client_id": access_id,
        "access_token": token,
        "sign": sign,
        "t": t,
        "sign_method": "HMAC-SHA256",
        "Content-Type": "application/json",
    }
    resp = requests.post(f"{_tuya_base_url(region)}{path}", headers=headers, data=body, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"Tuya styrningsfel: {data.get('msg', data)}")


st.title("Brytare")

if "homey_id" not in st.secrets or "homey_token" not in st.secrets:
    st.warning("Saknar `homey_id` eller `homey_token` i secrets.")
    st.stop()

homey_id = st.secrets["homey_id"]
homey_token = st.secrets["homey_token"]

tuya_access_id = st.secrets.get("tuya_access_id", "")
tuya_access_secret = st.secrets.get("tuya_access_secret", "")
tuya_region = st.secrets.get("tuya_region", "eu")

try:
    alla_enheter, alla_enheter_lista = hamta_alla_enheter(homey_id, homey_token)
except Exception as exc:
    st.error(f"Kunde inte hämta enheter från Homey Pro: {type(exc).__name__}: {exc}")
    st.stop()

# Läs in verklig status (på/av) för knapparnas färg
for b in BRYTARE:
    state_key = f"{b['nyckel']}_pa"
    st.session_state.setdefault(state_key, False)
    if b.get("typ") == "tuya":
        if tuya_access_id and tuya_access_secret:
            device_id = st.secrets.get(b["tuya_device_id_secret"], b.get("tuya_default_device_id", ""))
            try:
                tuya_status = tuya_hamta_status(tuya_access_id, tuya_access_secret, tuya_region, device_id)
                if tuya_status is not None:
                    st.session_state[state_key] = tuya_status
            except Exception:
                pass
    else:
        pa_kandidater = [b["pa_namn"], *b.get("pa_kandidater", []), b["etikett"].lower()]
        enhet = _hitta_enhet(alla_enheter, alla_enheter_lista, b, *pa_kandidater)
        if enhet and isinstance(enhet.get("onoff"), bool):
            st.session_state[state_key] = enhet["onoff"]

css_regler = ['[data-testid="stSidebarNav"] { display: none; }']
for b in BRYTARE:
    state_key = f"{b['nyckel']}_pa"
    ar_pa = st.session_state[state_key]
    knapp_bild = _knapp_data_uri(ar_pa, b["etikett"])
    btn_key = f"{b['nyckel']}_rund_knapp"
    css_regler.append(
        f"""
        .st-key-{btn_key} button {{
            width: 170px !important;
            height: 170px !important;
            min-height: 170px !important;
            border-radius: 50% !important;
            padding: 0 !important;
            border: none !important;
            background-color: transparent !important;
            background-image: url("{knapp_bild}") !important;
            background-size: cover !important;
            background-position: center !important;
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2) !important;
            color: transparent !important;
            transition: transform 0.12s ease !important;
        }}
        .st-key-{btn_key} button:hover {{
            transform: scale(1.04) !important;
        }}
        .st-key-{btn_key} button:active {{
            transform: scale(0.96) !important;
        }}
        .st-key-{btn_key} button * {{
            color: transparent !important;
        }}
        """
    )

st.markdown(f"<style>{''.join(css_regler)}</style>", unsafe_allow_html=True)

# Gruppera brytare per rum i den ordning de står i BRYTARE
rum_grupper: dict[str, list[dict]] = {}
for b in BRYTARE:
    rum_namn = b.get("rum", "Övrigt")
    rum_grupper.setdefault(rum_namn, []).append(b)

for rum_namn, rum_brytare in rum_grupper.items():
    st.subheader(rum_namn)
    antal_kolumner = max(len(rum_brytare), 4)
    kolumner = st.columns(antal_kolumner)

    for kol, b in zip(kolumner, rum_brytare):
        state_key = f"{b['nyckel']}_pa"
        dim_open_key = f"{b['nyckel']}_dim_oppen"
        st.session_state.setdefault(dim_open_key, False)
        ar_pa = st.session_state[state_key]
        btn_key = f"{b['nyckel']}_rund_knapp"

        with kol:
            if st.button(" ", key=btn_key):
                try:
                    if b.get("typ") == "tuya":
                        if not tuya_access_id or not tuya_access_secret:
                            st.error("Saknar `tuya_access_id` eller `tuya_access_secret` i secrets.")
                            st.stop()
                        device_id = st.secrets.get(b["tuya_device_id_secret"], b.get("tuya_default_device_id", ""))
                        nytt_lage = not ar_pa
                        tuya_styr_enhet(tuya_access_id, tuya_access_secret, tuya_region, device_id, nytt_lage)
                        st.session_state[state_key] = nytt_lage
                        tuya_hamta_status.clear()
                    else:
                        pa_kandidater = [b["pa_namn"], *b.get("pa_kandidater", []), b["etikett"].lower()]
                        pa_enhet = _hitta_enhet(alla_enheter, alla_enheter_lista, b, *pa_kandidater)
                        if b.get("har_dimmer"):
                            if not ar_pa:
                                if not pa_enhet or not pa_enhet.get("id"):
                                    forslag = _liknande_namn(alla_enheter_lista, b["pa_namn"])
                                    extra = f" Liknande i Homey: {', '.join(forslag)}." if forslag else ""
                                    st.error(f"Hittade inte '{b['pa_namn']}' i Homey Pro.{extra}")
                                    st.stop()
                                tryck_knapp(homey_id, homey_token, pa_enhet["id"], pa_enhet["capability"], True)
                                st.session_state[state_key] = True
                                st.session_state[dim_open_key] = True
                                hamta_alla_enheter.clear()
                            else:
                                st.session_state[dim_open_key] = not st.session_state[dim_open_key]
                        else:
                            if not ar_pa:
                                if not pa_enhet or not pa_enhet.get("id"):
                                    forslag = _liknande_namn(alla_enheter_lista, b["pa_namn"])
                                    extra = f" Liknande i Homey: {', '.join(forslag)}." if forslag else ""
                                    st.error(f"Hittade inte '{b['pa_namn']}' i Homey Pro.{extra}")
                                    st.stop()
                                tryck_knapp(homey_id, homey_token, pa_enhet["id"], pa_enhet["capability"], True)
                                st.session_state[state_key] = True
                                hamta_alla_enheter.clear()
                            else:
                                av_kandidater = [b["av_namn"], *b.get("av_kandidater", [])]
                                av_enhet = _hitta_enhet(alla_enheter, alla_enheter_lista, b, *av_kandidater)
                                flow_av = st.secrets.get(b["flow_av_secret"])
                                if av_enhet and av_enhet.get("id"):
                                    av_val = False if av_enhet["capability"] == "onoff" else True
                                    tryck_knapp(homey_id, homey_token, av_enhet["id"], av_enhet["capability"], av_val)
                                elif flow_av:
                                    trigga_flow(homey_id, homey_token, flow_av)
                                elif pa_enhet and pa_enhet.get("id"):
                                    av_val = False if pa_enhet["capability"] == "onoff" else True
                                    tryck_knapp(homey_id, homey_token, pa_enhet["id"], pa_enhet["capability"], av_val)
                                else:
                                    forslag = _liknande_namn(alla_enheter_lista, b["av_namn"])
                                    extra = f" Liknande i Homey: {', '.join(forslag)}." if forslag else ""
                                    st.warning(
                                        f"Ingen '{b['av_namn']}' hittades (testade: {', '.join(av_kandidater)}).{extra} "
                                        f"Lägg till den i Homey eller ange `{b['flow_av_secret']}` i secrets."
                                    )
                                    st.stop()
                                st.session_state[state_key] = False
                                hamta_alla_enheter.clear()
                    st.rerun()
                except Exception as exc:
                    st.error(f"Kunde inte ändra status: {type(exc).__name__}: {exc}")

            if not b.get("har_dimmer") and ar_pa and b.get("typ") != "tuya":
                if st.button("Släck", key=f"{b['nyckel']}_force_off"):
                    try:
                        pa_kandidater = [b["pa_namn"], *b.get("pa_kandidater", []), b["etikett"].lower()]
                        pa_enhet = _hitta_enhet(alla_enheter, alla_enheter_lista, b, *pa_kandidater)
                        if pa_enhet and pa_enhet.get("id"):
                            satt_capability(homey_id, homey_token, pa_enhet["id"], "onoff", False)
                        st.session_state[state_key] = False
                        hamta_alla_enheter.clear()
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Kunde inte släcka: {type(exc).__name__}: {exc}")

            if b.get("har_dimmer") and st.session_state[dim_open_key]:
                pa_kandidater = [b["pa_namn"], *b.get("pa_kandidater", []), b["etikett"].lower()]
                dim_enhet = _hitta_enhet(alla_enheter, alla_enheter_lista, b, *pa_kandidater)
                if dim_enhet and dim_enhet.get("id"):
                    start_pct = int(round((dim_enhet.get("dim") if dim_enhet.get("dim") is not None else 1.0) * 100))
                    niva = st.slider(
                        "Ljusstyrka",
                        min_value=0,
                        max_value=100,
                        value=start_pct,
                        key=f"{b['nyckel']}_dim_slider",
                    )
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Sätt", key=f"{b['nyckel']}_dim_apply", use_container_width=True):
                            try:
                                if dim_enhet["capability"] == "onoff":
                                    satt_capability(homey_id, homey_token, dim_enhet["id"], "onoff", niva > 0)
                                if dim_enhet.get("has_dim"):
                                    satt_capability(homey_id, homey_token, dim_enhet["id"], "dim", niva / 100.0)
                                st.session_state[state_key] = niva > 0
                                st.session_state[dim_open_key] = False
                                hamta_alla_enheter.clear()
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Kunde inte ändra dimmer: {type(exc).__name__}: {exc}")
                    with c2:
                        if st.button("Släck", key=f"{b['nyckel']}_dim_off", use_container_width=True):
                            try:
                                av_kandidater = [b["av_namn"], *b.get("av_kandidater", [])]
                                av_enhet = _hitta_enhet(alla_enheter, alla_enheter_lista, b, *av_kandidater)
                                flow_av = st.secrets.get(b["flow_av_secret"])
                                if av_enhet and av_enhet.get("id"):
                                    av_val = False if av_enhet["capability"] == "onoff" else True
                                    tryck_knapp(homey_id, homey_token, av_enhet["id"], av_enhet["capability"], av_val)
                                elif flow_av:
                                    trigga_flow(homey_id, homey_token, flow_av)
                                else:
                                    satt_capability(homey_id, homey_token, dim_enhet["id"], "onoff", False)
                                st.session_state[state_key] = False
                                st.session_state[dim_open_key] = False
                                hamta_alla_enheter.clear()
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Kunde inte släcka: {type(exc).__name__}: {exc}")

    st.divider()

exp_enheter, exp_flows = st.columns(2)

with exp_enheter:
    with st.expander("Visa enhetsnamn i Homey"):
        if st.button("Uppdatera enhetslista"):
            hamta_alla_enheter.clear()
            st.rerun()
        detaljer = [
            {
                "name": p.get("name"),
                "has_dim": p.get("has_dim"),
                "onoff": p.get("onoff"),
                "id": p.get("id"),
            }
            for p in sorted(alla_enheter_lista, key=lambda x: (x.get("name") or "").lower())
        ]
        st.dataframe(detaljer, use_container_width=True, hide_index=True)

with exp_flows:
    with st.expander("Visa flows i Homey"):
        if st.button("Uppdatera flowlista"):
            hamta_alla_flows.clear()
            st.rerun()
        try:
            alla_flows = hamta_alla_flows(homey_id, homey_token)
            sok = st.text_input("Filtrera flows", placeholder="t.ex. trappa").strip().lower()
            visade_flows = [f for f in alla_flows if not sok or sok in (f["name"] or "").lower()]
            st.dataframe(visade_flows, use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(f"Kunde inte hämta flows från Homey Pro: {type(exc).__name__}: {exc}")
