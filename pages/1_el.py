import math
from datetime import datetime
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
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
    if st.button("El – Överblick", use_container_width=True):
        st.switch_page("pages/1_el.py")
    if st.button("Brytare", use_container_width=True):
        st.switch_page("pages/1_1brytare.py")
    if st.button("Sammanställning", use_container_width=True):
        st.switch_page("pages/1_2samman.py")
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


def _bygg_pris_df(pris_lista: list) -> pd.DataFrame:
    rader = []
    for p in pris_lista:
        starts_at = p.get("startsAt")
        total = p.get("total")
        if starts_at and isinstance(total, (int, float)):
            dt = datetime.fromisoformat(starts_at).astimezone(
                ZoneInfo("Europe/Stockholm")
            )
            p_val = float(total)
            if p_val < 0.8:
                niva = "Under 0,80 kr"
            elif p_val <= 1.5:
                niva = "0,80 – 1,50 kr"
            else:
                niva = "Över 1,50 kr"
            rader.append(
                {
                    "Tid": dt.strftime("%H:%M"),
                    "Pris (kr/kWh)": p_val,
                    "Nivå": niva,
                }
            )
    return pd.DataFrame(rader) if rader else pd.DataFrame(columns=["Tid", "Pris (kr/kWh)", "Nivå"])


def visa_prisdiagram(df: pd.DataFrame, rubrik: str, period: str):
    st.subheader(rubrik)
    if df.empty:
        st.info(f"Inga priser hittades för {period} ännu.")
        return

    st.markdown(
        "**Grön:** Under 0,80 kr/kWh &nbsp;&nbsp;|&nbsp;&nbsp; **Gul:** 0,80–1,50 kr/kWh &nbsp;&nbsp;|&nbsp;&nbsp; **Röd:** Över 1,50 kr/kWh"
    )

    farg_skala = alt.Scale(
        domain=["Under 0,80 kr", "0,80 – 1,50 kr", "Över 1,50 kr"],
        range=["#2ecc71", "#f1c40f", "#e74c3c"],
    )

    pris_staplar = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("Tid:N", title="Tid", axis=alt.Axis(labelAngle=-45, labelOverlap=True)),
            y=alt.Y("Pris (kr/kWh):Q", title="Pris (kr/kWh)"),
            color=alt.Color("Nivå:N", scale=farg_skala, legend=None),
            tooltip=["Tid", alt.Tooltip("Pris (kr/kWh):Q", format=".2f"), "Nivå"],
        )
        .properties(height=320)
    )

    st.altair_chart(pris_staplar, use_container_width=True)

    min_rad = df.loc[df["Pris (kr/kWh)"].idxmin()]
    max_rad = df.loc[df["Pris (kr/kWh)"].idxmax()]
    p1, p2, p3 = st.columns(3)
    p1.metric(f"Snitt {period}", f"{df['Pris (kr/kWh)'].mean():.2f} kr/kWh")
    p2.metric(f"Lägst {period}", f"{min_rad['Pris (kr/kWh)']:.2f} kr/kWh", f"kl {min_rad['Tid']}")
    p3.metric(f"Högst {period}", f"{max_rad['Pris (kr/kWh)']:.2f} kr/kWh", f"kl {max_rad['Tid']}")


@st.cache_data(ttl=1800)
def zaptec_hamta_token(username: str, password: str) -> str:
    resp = requests.post(
        "https://api.zaptec.com/oauth/token",
        data={
            "grant_type": "password",
            "username": username,
            "password": password,
        },
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "EvaTorbjornStreamlit/1.0",
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


@st.cache_data(ttl=55)
def hamta_zaptec_summering(username: str, password: str, charger_id: str = "", igar_datum: str = "", forra_manad_str: str = ""):
    token = zaptec_hamta_token(username, password)
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "EvaTorbjornStreamlit/1.0",
    }

    if not charger_id:
        r_chargers = requests.get("https://api.zaptec.com/api/chargers", headers=headers, timeout=10)
        r_chargers.raise_for_status()
        chargers = r_chargers.json().get("Data") or []
        if not chargers:
            return 0.0, 0.0, 0.0
        charger_id = chargers[0].get("Id", "")

    # Aktuell effekt (StateId 513 = TotalChargePower i W)
    effekt_w = 0.0
    r_state = requests.get(
        f"https://api.zaptec.com/api/chargers/{charger_id}/state",
        headers=headers,
        timeout=10,
    )
    r_state.raise_for_status()
    for obs in (r_state.json() or []):
        if obs.get("StateId") == 513:
            try:
                effekt_w = float(obs.get("ValueAsString", 0))
            except (TypeError, ValueError):
                effekt_w = 0.0
            break

    # Historik för att dra bort igår och förra månaden
    laddat_igar = 0.0
    laddat_manad = 0.0
    r_hist = requests.get(
        "https://api.zaptec.com/api/chargehistory",
        params={"ChargerId": charger_id, "DetailLevel": 0, "PageSize": 100},
        headers=headers,
        timeout=10,
    )
    r_hist.raise_for_status()
    for s in (r_hist.json().get("Data") or []):
        start_raw = s.get("StartDateTime", "")
        energi = s.get("Energy")
        if start_raw and isinstance(energi, (int, float)):
            start_dt = pd.to_datetime(start_raw, utc=True, errors="coerce")
            if pd.notna(start_dt):
                lokal = start_dt.tz_convert("Europe/Stockholm")
                d_str = lokal.strftime("%Y-%m-%d")
                m_str = lokal.strftime("%Y-%m")
                if igar_datum and d_str == igar_datum:
                    laddat_igar += float(energi)
                if forra_manad_str and m_str == forra_manad_str:
                    laddat_manad += float(energi)

    return effekt_w, laddat_igar, laddat_manad


@st.cache_data(ttl=300)
def hamta_tibber_data(token: str):
    query = """
    {
      viewer {
        homes {
          currentSubscription {
            priceInfo(resolution: QUARTER_HOURLY) {
              current {
                total
                currency
              }
              today {
                startsAt
                total
              }
              tomorrow {
                startsAt
                total
              }
            }
          }
          dag: consumption(resolution: DAILY, last: 2) {
            nodes {
              from
              consumption
            }
          }
          manad: consumption(resolution: MONTHLY, last: 2) {
            nodes {
              from
              consumption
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
        price_info = ((home.get("currentSubscription") or {}).get("priceInfo") or {})
        current = price_info.get("current")
        pris = current["total"] if current else None
        valuta = current["currency"] if current else None

        df_idag = _bygg_pris_df(price_info.get("today") or [])
        df_imorgon = _bygg_pris_df(price_info.get("tomorrow") or [])

        dag_nodes = ((home.get("dag") or {}).get("nodes") or [])
        dag_sorterad = sorted(
            [n for n in dag_nodes if isinstance(n.get("consumption"), (int, float))],
            key=lambda n: str(n.get("from", "")),
        )
        igar_kwh = None
        igar_datum = ""
        if dag_sorterad:
            igar_kwh = float(dag_sorterad[-1]["consumption"])
            igar_datum = str(dag_sorterad[-1].get("from", ""))[:10]

        manad_nodes = ((home.get("manad") or {}).get("nodes") or [])
        manad_sorterad = sorted(
            [n for n in manad_nodes if isinstance(n.get("consumption"), (int, float))],
            key=lambda n: str(n.get("from", "")),
        )
        forra_manaden_kwh = None
        forra_manad_str = ""
        manad_etikett = "Tibber"
        if manad_sorterad:
            senaste = manad_sorterad[-1]
            forra_manaden_kwh = float(senaste["consumption"])
            forra_manad_str = str(senaste.get("from", ""))[:7]
            manad_etikett = f"Tibber ({forra_manad_str})"

        if pris is not None or igar_kwh is not None or forra_manaden_kwh is not None or not df_idag.empty or not df_imorgon.empty:
            return pris, valuta, igar_kwh, igar_datum, forra_manaden_kwh, forra_manad_str, manad_etikett, df_idag, df_imorgon
    tom = pd.DataFrame(columns=["Tid", "Pris (kr/kWh)", "Nivå"])
    return None, None, None, "", None, "", "Tibber", tom, tom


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

    return total_w, temperaturer


st.title("Tolleröd")


@st.fragment(run_every=60)
def visa_energi():
    total_w = None
    effekt_text = "Väntar på data"
    effekt_delta = "Homey Energy Dongle"
    temperaturer = {"kok": None, "sovrum": None, "kallare": None, "stugan": None}

    if "homey_id" in st.secrets and "homey_token" in st.secrets:
        try:
            total_w, temperaturer = hamta_homey_data(
                st.secrets["homey_id"], st.secrets["homey_token"]
            )
            effekt_delta = "Exkl. billaddning"
        except Exception as exc:
            effekt_delta = f"Homey-fel: {type(exc).__name__}"

    pris_text = "Väntar på data"
    pris_delta = "Tibber"
    igar_kwh = None
    igar_datum = ""
    forra_manaden_kwh = None
    forra_manad_str = ""
    manad_etikett = "Tibber"
    df_idag = pd.DataFrame(columns=["Tid", "Pris (kr/kWh)", "Nivå"])
    df_imorgon = pd.DataFrame(columns=["Tid", "Pris (kr/kWh)", "Nivå"])

    if "tibber_token" in st.secrets:
        try:
            (
                total,
                currency,
                igar_kwh,
                igar_datum,
                forra_manaden_kwh,
                forra_manad_str,
                manad_etikett,
                df_idag,
                df_imorgon,
            ) = hamta_tibber_data(st.secrets["tibber_token"])
            if total is not None:
                pris_text = f"{total:.2f} {currency}/kWh"
                pris_delta = "Uppdaterat via Tibber"
        except Exception:
            pris_delta = "Kunde inte hämta Tibber"

    # Hämta Zaptec-data och dra bort billaddning
    zaptec_w = 0.0
    laddat_igar = 0.0
    laddat_manad = 0.0
    z_user = st.secrets.get("zaptec_username", "")
    z_pass = st.secrets.get("zaptec_password", "")
    z_id = st.secrets.get("zaptec_charger_id", "")

    if z_user and z_pass:
        try:
            zaptec_w, laddat_igar, laddat_manad = hamta_zaptec_summering(
                z_user, z_pass, z_id, igar_datum, forra_manad_str
            )
        except Exception:
            pass

    if total_w is not None:
        hus_w = max(0.0, total_w - zaptec_w)
        effekt_text = f"{hus_w:.0f} W"

    igar_text = "Väntar på data"
    igar_delta = "Exkl. billaddning"
    if igar_kwh is not None:
        hus_igar = max(0.0, igar_kwh - laddat_igar)
        igar_text = f"{hus_igar:.1f} kWh"

    manad_text = "Väntar på data"
    if forra_manaden_kwh is not None:
        hus_manad = max(0.0, forra_manaden_kwh - laddat_manad)
        manad_text = f"{hus_manad:.0f} kWh"
        manad_etikett = f"{manad_etikett} exkl. bil"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Husets effekt", effekt_text, effekt_delta)
    col2.metric("Aktuellt elpris", pris_text, pris_delta)
    col3.metric("Igår", igar_text, igar_delta)
    col4.metric("Förra månaden", manad_text, manad_etikett)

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

    st.divider()

    visa_prisdiagram(df_idag, "Dagens elpris per kWh (kvartspris)", "idag")

    st.divider()

    visa_prisdiagram(df_imorgon, "Morgondagens elpris per kWh (kvartspris)", "imorgon")


visa_energi()
