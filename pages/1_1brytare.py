import hashlib
import hmac
import json
import time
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
        st.switch_page("pages/2_lankar.py")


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
st.title("Tuya – Brytare")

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

