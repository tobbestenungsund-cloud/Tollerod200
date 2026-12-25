from datetime import datetime
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Sammanställning – Eva o Torbjörn", layout="wide")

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


@st.cache_data(ttl=300)
def hamta_tibber_idag_pris(token: str) -> pd.DataFrame:
    query = """
    {
      viewer {
        homes {
          currentSubscription {
            priceInfo(resolution: QUARTER_HOURLY) {
              today {
                startsAt
                total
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
        today_list = (
            ((home.get("currentSubscription") or {}).get("priceInfo") or {}).get("today")
            or []
        )
        if today_list:
            rader = []
            for p in today_list:
                starts_at = p.get("startsAt")
                total = p.get("total")
                if starts_at and isinstance(total, (int, float)):
                    dt = datetime.fromisoformat(starts_at).astimezone(
                        ZoneInfo("Europe/Stockholm")
                    )
                    pris = float(total)
                    if pris < 0.8:
                        niva = "Under 0,80 kr"
                    elif pris <= 1.5:
                        niva = "0,80 – 1,50 kr"
                    else:
                        niva = "Över 1,50 kr"
                    rader.append(
                        {
                            "Tid": dt.strftime("%H:%M"),
                            "Pris (kr/kWh)": pris,
                            "Nivå": niva,
                        }
                    )
            if rader:
                return pd.DataFrame(rader)
    return pd.DataFrame(columns=["Tid", "Pris (kr/kWh)", "Nivå"])


@st.cache_data(ttl=300)
def hamta_tibber_vecka(token: str) -> pd.DataFrame:
    query = """
    {
      viewer {
        homes {
          consumption(resolution: DAILY, last: 7) {
            nodes {
              from
              consumption
              cost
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
        nodes = ((home.get("consumption") or {}).get("nodes") or [])
        if nodes:
            rader = []
            for n in nodes:
                datum = str(n.get("from", ""))[:10]
                kwh = n.get("consumption")
                cost = n.get("cost")
                if datum and isinstance(kwh, (int, float)):
                    kwh_f = float(kwh)
                    cost_f = float(cost) if isinstance(cost, (int, float)) else None
                    medelpris = (cost_f / kwh_f) if (cost_f is not None and kwh_f > 0) else None
                    rader.append(
                        {
                            "Datum": datum,
                            "Elförbrukning (kWh)": kwh_f,
                            "Kostnad (kr)": cost_f,
                            "Medelpris (kr/kWh)": medelpris,
                        }
                    )
            if rader:
                return pd.DataFrame(rader).sort_values("Datum").set_index("Datum")
    return pd.DataFrame(columns=["Elförbrukning (kWh)", "Kostnad (kr)", "Medelpris (kr/kWh)"])


@st.cache_data(ttl=1800)
def hamta_open_meteo_vecka(lat: float = 57.90, lon: float = 12.06) -> pd.DataFrame:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_mean",
        "past_days": 7,
        "forecast_days": 0,
        "timezone": "Europe/Stockholm",
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    daily = resp.json().get("daily") or {}
    datum_lista = daily.get("time") or []
    temp_lista = daily.get("temperature_2m_mean") or []
    rader = []
    for datum, temp in zip(datum_lista, temp_lista):
        if datum and isinstance(temp, (int, float)):
            rader.append({"Datum": str(datum), "Medeltemp (°C)": float(temp)})
    if rader:
        return pd.DataFrame(rader).sort_values("Datum").set_index("Datum")
    return pd.DataFrame(columns=["Medeltemp (°C)"])


st.title("Sammanställning")

if "tibber_token" not in st.secrets:
    st.warning("Saknar `tibber_token` i secrets.")
    st.stop()

# --- Dagens elpris per kWh (kvartspris) ---
st.subheader("Dagens elpris per kWh (kvartspris)")
try:
    df_idag = hamta_tibber_idag_pris(st.secrets["tibber_token"])
except Exception as exc:
    st.error(f"Kunde inte hämta dagens priser från Tibber: {type(exc).__name__}")
    df_idag = pd.DataFrame(columns=["Tid", "Pris (kr/kWh)", "Nivå"])

if df_idag.empty:
    st.info("Inga priser hittades för idag.")
else:
    st.markdown(
        "**Grön:** Under 0,80 kr/kWh &nbsp;&nbsp;|&nbsp;&nbsp; **Gul:** 0,80–1,50 kr/kWh &nbsp;&nbsp;|&nbsp;&nbsp; **Röd:** Över 1,50 kr/kWh"
    )

    p_min = min(0.0, float(df_idag["Pris (kr/kWh)"].min()))
    p_max = max(float(df_idag["Pris (kr/kWh)"].max()), 0.1)

    def offset(v: float) -> float:
        return max(0.0, min(1.0, (v - p_min) / (p_max - p_min)))

    linje_gradient = alt.Gradient(
        gradient="linear",
        x1=0,
        x2=0,
        y1=1,
        y2=0,
        stops=[
            alt.GradientStop(color="#2ecc71", offset=0.0),
            alt.GradientStop(color="#2ecc71", offset=offset(0.8)),
            alt.GradientStop(color="#f1c40f", offset=offset(0.8)),
            alt.GradientStop(color="#f1c40f", offset=offset(1.5)),
            alt.GradientStop(color="#e74c3c", offset=offset(1.5)),
            alt.GradientStop(color="#e74c3c", offset=1.0),
        ],
    )

    pris_linje = (
        alt.Chart(df_idag)
        .mark_line(stroke=linje_gradient, strokeWidth=3)
        .encode(
            x=alt.X("Tid:N", title="Tid", axis=alt.Axis(labelAngle=-45, labelOverlap=True)),
            y=alt.Y(
                "Pris (kr/kWh):Q",
                title="Pris (kr/kWh)",
                scale=alt.Scale(domain=[p_min, p_max]),
            ),
        )
    )

    pris_punkter = (
        alt.Chart(df_idag)
        .mark_circle(size=30, opacity=0.0)
        .encode(
            x="Tid:N",
            y="Pris (kr/kWh):Q",
            tooltip=["Tid", alt.Tooltip("Pris (kr/kWh):Q", format=".2f"), "Nivå"],
        )
    )

    st.altair_chart(
        (pris_linje + pris_punkter).properties(height=320),
        use_container_width=True,
    )

    min_rad = df_idag.loc[df_idag["Pris (kr/kWh)"].idxmin()]
    max_rad = df_idag.loc[df_idag["Pris (kr/kWh)"].idxmax()]
    p1, p2, p3 = st.columns(3)
    p1.metric("Snitt idag", f"{df_idag['Pris (kr/kWh)'].mean():.2f} kr/kWh")
    p2.metric("Lägst idag", f"{min_rad['Pris (kr/kWh)']:.2f} kr/kWh", f"kl {min_rad['Tid']}")
    p3.metric("Högst idag", f"{max_rad['Pris (kr/kWh)']:.2f} kr/kWh", f"kl {max_rad['Tid']}")

st.divider()

# --- Veckoöversikt ---
st.subheader("Elförbrukning & medeltemperatur senaste 7 dagarna")

try:
    df_vecka = hamta_tibber_vecka(st.secrets["tibber_token"])
except Exception as exc:
    st.error(f"Kunde inte hämta förbrukning från Tibber: {type(exc).__name__}")
    df_vecka = pd.DataFrame(columns=["Elförbrukning (kWh)", "Kostnad (kr)", "Medelpris (kr/kWh)"])

try:
    df_temp = hamta_open_meteo_vecka()
except Exception as exc:
    st.error(f"Kunde inte hämta temperatur från Open-Meteo: {type(exc).__name__}")
    df_temp = pd.DataFrame(columns=["Medeltemp (°C)"])

df_sammanslagen = df_vecka.join(df_temp, how="outer").sort_index()

if df_sammanslagen.empty:
    st.info("Ingen data hittades att visa.")
else:
    st.markdown(
        "**Röd linje (vänster skala):** Elförbrukning (kWh) &nbsp;&nbsp;|&nbsp;&nbsp; **Blå linje (höger skala):** Medeltemperatur i Tolleröd (°C)"
    )

    df_plot = df_sammanslagen.reset_index()

    base = alt.Chart(df_plot).encode(
        x=alt.X("Datum:N", title="Datum", axis=alt.Axis(labelAngle=-45))
    )

    linje_el = base.mark_line(color="#e74c3c", strokeWidth=3, point=True).encode(
        y=alt.Y(
            "Elförbrukning (kWh):Q",
            title="Elförbrukning (kWh)",
            axis=alt.Axis(titleColor="#e74c3c", labelColor="#e74c3c"),
        ),
        tooltip=[
            "Datum",
            alt.Tooltip("Elförbrukning (kWh):Q", format=".1f"),
            alt.Tooltip("Kostnad (kr):Q", format=".2f"),
            alt.Tooltip("Medelpris (kr/kWh):Q", format=".2f"),
        ],
    )

    temp_serie = df_plot["Medeltemp (°C)"].dropna()
    if not temp_serie.empty:
        t_min = float(temp_serie.min()) - 1.0
        t_max = float(temp_serie.max()) + 1.0
        temp_scale = alt.Scale(domain=[t_min, t_max], zero=False)
    else:
        temp_scale = alt.Scale(zero=False)

    linje_temp = base.mark_line(color="#2b7de9", strokeWidth=3, point=True).encode(
        y=alt.Y(
            "Medeltemp (°C):Q",
            title="Medeltemperatur (°C)",
            scale=temp_scale,
            axis=alt.Axis(
                titleColor="#2b7de9",
                labelColor="#2b7de9",
                tickCount=10,
                orient="right",
            ),
        ),
        tooltip=["Datum", alt.Tooltip("Medeltemp (°C):Q", format=".1f")],
    )

    diagram = alt.layer(linje_el, linje_temp).resolve_scale(y="independent").properties(height=400)
    st.altair_chart(diagram, use_container_width=True)

    c1, c2, c3, c4 = st.columns(4)
    if not df_vecka.empty:
        total_kwh = df_vecka["Elförbrukning (kWh)"].sum()
        total_kostnad = df_vecka["Kostnad (kr)"].dropna().sum()
        snitt_pris = (total_kostnad / total_kwh) if total_kwh > 0 else 0.0
        c1.metric("Totalt senaste 7 dagarna", f"{total_kwh:.1f} kWh")
        c2.metric("Total kostnad senaste 7 dagarna", f"{total_kostnad:.2f} kr")
        c3.metric("Snittpris (viktat)", f"{snitt_pris:.2f} kr/kWh")
    if not df_temp.empty:
        c4.metric("Snittemperatur senaste 7 dagarna", f"{df_temp['Medeltemp (°C)'].mean():.1f} °C")

    st.divider()
    st.subheader("Veckoöversikt (tabell)")
    kolumner = ["Elförbrukning (kWh)", "Kostnad (kr)", "Medelpris (kr/kWh)", "Medeltemp (°C)"]
    befintliga = [k for k in kolumner if k in df_sammanslagen.columns]
    st.dataframe(
        df_sammanslagen[befintliga],
        use_container_width=True,
        column_config={
            "Elförbrukning (kWh)": st.column_config.NumberColumn(format="%.1f kWh"),
            "Kostnad (kr)": st.column_config.NumberColumn(format="%.2f kr"),
            "Medelpris (kr/kWh)": st.column_config.NumberColumn(format="%.2f kr/kWh"),
            "Medeltemp (°C)": st.column_config.NumberColumn(format="%.1f °C"),
        },
    )
