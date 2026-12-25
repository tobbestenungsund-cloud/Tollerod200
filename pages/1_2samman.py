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
def hamta_tibber_vecka(token: str) -> pd.DataFrame:
    query = """
    {
      viewer {
        homes {
          consumption(resolution: DAILY, last: 7) {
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
        nodes = ((home.get("consumption") or {}).get("nodes") or [])
        if nodes:
            rader = []
            for n in nodes:
                datum = str(n.get("from", ""))[:10]
                kwh = n.get("consumption")
                if datum and isinstance(kwh, (int, float)):
                    rader.append({"Datum": datum, "kWh": float(kwh)})
            if rader:
                return pd.DataFrame(rader).sort_values("Datum").set_index("Datum")
    return pd.DataFrame(columns=["kWh"])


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
st.subheader("Elförbrukning & medeltemperatur senaste 7 dagarna")

if "tibber_token" not in st.secrets:
    st.warning("Saknar `tibber_token` i secrets.")
    st.stop()

try:
    df_vecka = hamta_tibber_vecka(st.secrets["tibber_token"])
except Exception as exc:
    st.error(f"Kunde inte hämta förbrukning från Tibber: {type(exc).__name__}")
    df_vecka = pd.DataFrame(columns=["kWh"])

try:
    df_temp = hamta_open_meteo_vecka()
except Exception as exc:
    st.error(f"Kunde inte hämta temperatur från Open-Meteo: {type(exc).__name__}")
    df_temp = pd.DataFrame(columns=["Medeltemp (°C)"])

col_el, col_temp = st.columns(2)

with col_el:
    st.markdown("**Elförbrukning (kWh/dag)**")
    if df_vecka.empty:
        st.info("Ingen förbrukningsdata hittades för senaste veckan.")
    else:
        st.bar_chart(df_vecka["kWh"], height=300)
        st.metric("Totalt senaste 7 dagarna", f"{df_vecka['kWh'].sum():.1f} kWh")

with col_temp:
    st.markdown("**Medeltemperatur i Tolleröd (°C)**")
    if df_temp.empty:
        st.info("Ingen temperaturdata hittades från Open-Meteo.")
    else:
        st.line_chart(df_temp["Medeltemp (°C)"], height=300)
        st.metric("Snittemperatur senaste 7 dagarna", f"{df_temp['Medeltemp (°C)'].mean():.1f} °C")

st.divider()
st.subheader("Veckoöversikt (tabell)")
df_sammanslagen = df_vecka.join(df_temp, how="outer").sort_index()
if not df_sammanslagen.empty:
    st.dataframe(df_sammanslagen, use_container_width=True)
else:
    st.info("Ingen data att visa i tabellen.")
