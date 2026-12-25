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
                df = pd.DataFrame(rader).sort_values("Datum").set_index("Datum")
                return df
    return pd.DataFrame(columns=["kWh"])


st.title("Sammanställning")
st.subheader("Elförbrukning senaste 7 dagarna")

if "tibber_token" not in st.secrets:
    st.warning("Saknar `tibber_token` i secrets.")
    st.stop()

try:
    df_vecka = hamta_tibber_vecka(st.secrets["tibber_token"])
except Exception as exc:
    st.error(f"Kunde inte hämta förbrukning från Tibber: {type(exc).__name__}")
    st.stop()

if df_vecka.empty:
    st.info("Ingen förbrukningsdata hittades för senaste veckan.")
else:
    st.bar_chart(df_vecka["kWh"], height=340)

    total_vecka = df_vecka["kWh"].sum()
    snitt_dag = df_vecka["kWh"].mean()
    c1, c2 = st.columns(2)
    c1.metric("Totalt senaste 7 dagarna", f"{total_vecka:.1f} kWh")
    c2.metric("Snitt per dag", f"{snitt_dag:.1f} kWh")
