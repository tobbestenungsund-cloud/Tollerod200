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
                return (
                    pd.DataFrame(rader)
                    .drop_duplicates(subset=["Datum"], keep="last")
                    .sort_values("Datum")
                    .set_index("Datum")
                )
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
        return (
            pd.DataFrame(rader)
            .drop_duplicates(subset=["Datum"], keep="last")
            .sort_values("Datum")
            .set_index("Datum")
        )
    return pd.DataFrame(columns=["Medeltemp (°C)"])


# --- Zaptec API-hjälpfunktioner ---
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


@st.cache_data(ttl=120)
def zaptec_hamta_data(username: str, password: str, charger_id: str = "") -> tuple[dict, pd.DataFrame]:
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
            return {}, pd.DataFrame()
        charger = chargers[0]
        charger_id = charger.get("Id", "")
        charger_name = charger.get("Name", "Zaptec")
    else:
        r_charger = requests.get(f"https://api.zaptec.com/api/chargers/{charger_id}", headers=headers, timeout=10)
        r_charger.raise_for_status()
        charger = r_charger.json()
        charger_name = charger.get("Name", "Zaptec")

    # Hämta aktuell effekt (StateId 513 = TotalChargePower i W)
    r_state = requests.get(
        f"https://api.zaptec.com/api/chargers/{charger_id}/state",
        headers=headers,
        timeout=10,
    )
    r_state.raise_for_status()
    state_list = r_state.json() or []
    effekt_w = 0.0
    for obs in state_list:
        if obs.get("StateId") == 513:
            try:
                effekt_w = float(obs.get("ValueAsString", 0))
            except (TypeError, ValueError):
                effekt_w = 0.0
            break

    # Hämta upp till 100 laddsessioner och konvertera tider till svensk tidszon
    r_hist = requests.get(
        "https://api.zaptec.com/api/chargehistory",
        params={"ChargerId": charger_id, "DetailLevel": 0, "PageSize": 100},
        headers=headers,
        timeout=10,
    )
    r_hist.raise_for_status()
    sessions = r_hist.json().get("Data") or []
    rader = []
    for s in sessions:
        start_raw = s.get("StartDateTime", "")
        slut_raw = s.get("EndDateTime", "")
        energi = s.get("Energy")
        if start_raw and isinstance(energi, (int, float)):
            start_dt = pd.to_datetime(start_raw, utc=True, errors="coerce")
            slut_dt = pd.to_datetime(slut_raw, utc=True, errors="coerce")
            if pd.notna(start_dt):
                start_lokal = start_dt.tz_convert("Europe/Stockholm")
                slut_lokal = slut_dt.tz_convert("Europe/Stockholm") if pd.notna(slut_dt) else None
                rader.append(
                    {
                        "Start": start_lokal.strftime("%Y-%m-%d %H:%M"),
                        "Slut": slut_lokal.strftime("%Y-%m-%d %H:%M") if slut_lokal is not None else "",
                        "Datum": start_lokal.strftime("%Y-%m-%d"),
                        "Energi (kWh)": float(energi),
                    }
                )
    df_hist = pd.DataFrame(rader)
    info = {
        "name": charger_name,
        "id": charger_id,
        "power_kw": effekt_w / 1000.0,
        "online": charger.get("IsOnline", False),
    }
    return info, df_hist


st.title("Sammanställning")

if "tibber_token" not in st.secrets:
    st.warning("Saknar `tibber_token` i secrets.")
    st.stop()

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

# Hämta Zaptec-data tidigt så vi kan dra bort billaddning från husets siffror
z_user = st.secrets.get("zaptec_username", "")
z_pass = st.secrets.get("zaptec_password", "")
z_id = st.secrets.get("zaptec_charger_id", "")
z_info = {}
df_zaptec = pd.DataFrame()
zaptec_fel = None

if z_user and z_pass:
    try:
        z_info, df_zaptec = zaptec_hamta_data(z_user, z_pass, z_id)
    except Exception as exc:
        zaptec_fel = f"{type(exc).__name__}: {exc}"

# Beräkna Tibbers viktade snittpris först så att det kan visas i rutan högst upp
snitt_pris_tibber = 0.0
total_kwh_tmp = 0.0
total_kostnad_tibber_tmp = 0.0
if not df_vecka.empty:
    total_kwh_tmp = df_vecka["Elförbrukning (kWh)"].sum()
    total_kostnad_tibber_tmp = df_vecka["Kostnad (kr)"].dropna().sum()
    snitt_pris_tibber = (total_kostnad_tibber_tmp / total_kwh_tmp) if total_kwh_tmp > 0 else 0.0

# --- Rörliga och fasta avgifter högst upp ---
with st.expander("Avgifter – Kungälv Energi (inkl. moms)", expanded=True):
    a1, a2, a3, a4 = st.columns(4)
    eloverforing_ore = a1.number_input(
        "Elöverföring (öre/kWh)",
        min_value=0.0,
        value=24.63,
        step=0.01,
        format="%.2f",
    )
    energiskatt_ore = a2.number_input(
        "Energiskatt (öre/kWh)",
        min_value=0.0,
        value=45.00,
        step=0.01,
        format="%.2f",
    )
    fast_avgift_ar = a3.number_input(
        "Fast avgift (kr/år)",
        min_value=0.0,
        value=5153.75,
        step=1.0,
        format="%.2f",
    )
    natavgift_kr_per_kwh = (eloverforing_ore + energiskatt_ore) / 100.0
    total_pris_kr_per_kwh = snitt_pris_tibber + natavgift_kr_per_kwh
    fast_avgift_manad = fast_avgift_ar / 12.0
    a4.metric("Totalpris inkl. Tibber", f"{total_pris_kr_per_kwh:.2f} kr/kWh")

# Bygg daglig Zaptec-kWh-serie för att dra bort billaddning per dag
zaptec_per_dag = pd.Series(dtype=float)
if not df_zaptec.empty:
    zaptec_per_dag = df_zaptec.groupby("Datum")["Energi (kWh)"].sum()

# Justera vecko-dataframen till husets förbrukning EXKL. billaddning
df_hus = df_vecka.copy()
if not df_hus.empty:
    ladd_kwh = df_hus.index.map(lambda d: float(zaptec_per_dag.get(d, 0.0)))
    df_hus["Billaddning (kWh)"] = ladd_kwh
    df_hus["Elförbrukning (kWh)"] = (df_hus["Elförbrukning (kWh)"] - df_hus["Billaddning (kWh)"]).clip(lower=0.0)
    df_hus["Kostnad (kr)"] = df_hus["Elförbrukning (kWh)"] * total_pris_kr_per_kwh
    df_hus["Medelpris (kr/kWh)"] = total_pris_kr_per_kwh

total_hus_kwh_7d = float(df_hus["Elförbrukning (kWh)"].sum()) if not df_hus.empty else 0.0
total_ladd_kwh_7d = float(df_hus["Billaddning (kWh)"].sum()) if "Billaddning (kWh)" in df_hus.columns else 0.0

# --- Månadsuppskattning inkl. fast avgift ---
st.subheader("Uppskattad månadskostnad (inkl. fast avgift)")

st.caption("Exkl. billaddning")
m1, m2, m3 = st.columns(3)
m1.metric("Fast avgift / månad", f"{fast_avgift_manad:.2f} kr")
if total_kwh_tmp > 0:
    beraknad_manads_hus_kwh = total_hus_kwh_7d * (30.0 / 7.0)
    beraknad_rorlig_manad_hus = beraknad_manads_hus_kwh * total_pris_kr_per_kwh
    beraknad_total_manad_hus = beraknad_rorlig_manad_hus + fast_avgift_manad
    m2.metric("Uppskattad rörlig (30 d)", f"{beraknad_rorlig_manad_hus:.0f} kr")
    m3.metric("Uppskattad total (30 d)", f"{beraknad_total_manad_hus:.0f} kr")
else:
    m2.metric("Uppskattad rörlig (30 d)", "–")
    m3.metric("Uppskattad total (30 d)", "–")

st.caption("Inkl. billaddning")
m4, m5, m6 = st.columns(3)
m4.metric("Fast avgift / månad", f"{fast_avgift_manad:.2f} kr")
if total_kwh_tmp > 0:
    beraknad_manads_total_kwh = total_kwh_tmp * (30.0 / 7.0)
    beraknad_rorlig_manad_total = beraknad_manads_total_kwh * total_pris_kr_per_kwh
    beraknad_total_manad_total = beraknad_rorlig_manad_total + fast_avgift_manad
    m5.metric("Uppskattad rörlig (30 d)", f"{beraknad_rorlig_manad_total:.0f} kr")
    m6.metric("Uppskattad total (30 d)", f"{beraknad_total_manad_total:.0f} kr")
else:
    m5.metric("Uppskattad rörlig (30 d)", "–")
    m6.metric("Uppskattad total (30 d)", "–")

st.subheader("Elförbrukning (exkl. billaddning) & medeltemperatur senaste 7 dagarna")
if total_ladd_kwh_7d > 0:
    st.caption(f"Borträknad billaddning senaste 7 dagarna: **{total_ladd_kwh_7d:.1f} kWh**")

df_sammanslagen = df_hus.join(df_temp, how="outer").sort_index()

if df_sammanslagen.empty:
    st.info("Ingen data hittades att visa.")
else:
    st.markdown(
        "**Röd linje (vänster skala):** Elförbrukning exkl. billaddning (kWh) &nbsp;&nbsp;|&nbsp;&nbsp; **Blå linje (höger skala):** Medeltemperatur i Tolleröd (°C)"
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
    if not df_hus.empty:
        total_kostnad = df_hus["Kostnad (kr)"].dropna().sum()
        snitt_pris_total = (total_kostnad / total_hus_kwh_7d) if total_hus_kwh_7d > 0 else 0.0
        c1.metric("Totalt 7 d (exkl. bil)", f"{total_hus_kwh_7d:.1f} kWh")
        c2.metric("Rörlig kostnad 7 d", f"{total_kostnad:.2f} kr")
        c3.metric("Snittpris (viktat)", f"{snitt_pris_total:.2f} kr/kWh")
    if not df_temp.empty:
        c4.metric("Snittemperatur senaste 7 dagarna", f"{df_temp['Medeltemp (°C)'].mean():.1f} °C")

    st.divider()
    st.subheader("Veckoöversikt (tabell, exkl. billaddning)")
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

# --- Zaptec billaddning ---
st.divider()
st.subheader("Billaddning (Zaptec)")

if not z_user or not z_pass:
    st.info("Lägg in `zaptec_username` och `zaptec_password` i Streamlit Cloud → Secrets för att visa ladddata.")
elif zaptec_fel:
    st.error(f"Kunde inte hämta data från Zaptec: {zaptec_fel}")
elif not z_info:
    st.warning("Ingen Zaptec-laddare hittades på kontot.")
else:
    zc1, zc2, zc3 = st.columns(3)
    zc1.metric("Laddare", z_info["name"])
    zc2.metric("Aktuell effekt", f"{z_info['power_kw']:.2f} kW")
    if not df_zaptec.empty:
        zc3.metric("Senaste sessionen", f"{df_zaptec['Energi (kWh)'].iloc[0]:.2f} kWh")
    else:
        zc3.metric("Status", "Online" if z_info["online"] else "Offline")

    if not df_zaptec.empty:
        df_z = df_zaptec.copy()
        df_z["Datum_dt"] = pd.to_datetime(df_z["Datum"], errors="coerce")
        df_z["Uppskattad kostnad (kr)"] = df_z["Energi (kWh)"] * total_pris_kr_per_kwh

        st.caption(
            f"Rörlig laddkostnad beräknad med Tibbers snittpris (**{snitt_pris_tibber:.2f} kr/kWh**) + "
            f"Kungälv Energi (**{natavgift_kr_per_kwh:.2f} kr/kWh**) = **{total_pris_kr_per_kwh:.2f} kr/kWh**"
        )

        kol_vecka, kol_manad = st.columns(2)

        with kol_vecka:
            st.markdown("#### Kostnad per vecka")
            iso = df_z["Datum_dt"].dt.isocalendar()
            df_z["Vecka"] = iso["year"].astype(str) + "-V" + iso["week"].astype(str).str.zfill(2)
            df_per_vecka = (
                df_z.groupby("Vecka", as_index=False)[["Energi (kWh)", "Uppskattad kostnad (kr)"]]
                .sum()
                .sort_values("Vecka", ascending=False)
            )
            st.dataframe(
                df_per_vecka,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Energi (kWh)": st.column_config.NumberColumn(format="%.2f kWh"),
                    "Uppskattad kostnad (kr)": st.column_config.NumberColumn(format="%.2f kr"),
                },
            )

        with kol_manad:
            st.markdown("#### Kostnad per månad")
            df_z["Månad"] = df_z["Datum_dt"].dt.strftime("%Y-%m")
            df_per_manad = (
                df_z.groupby("Månad", as_index=False)[["Energi (kWh)", "Uppskattad kostnad (kr)"]]
                .sum()
                .sort_values("Månad", ascending=False)
            )
            st.dataframe(
                df_per_manad,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Energi (kWh)": st.column_config.NumberColumn(format="%.2f kWh"),
                    "Uppskattad kostnad (kr)": st.column_config.NumberColumn(format="%.2f kr"),
                },
            )

        with st.expander("Visa alla laddsessioner"):
            st.dataframe(
                df_z[["Start", "Slut", "Energi (kWh)", "Uppskattad kostnad (kr)"]],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Energi (kWh)": st.column_config.NumberColumn(format="%.2f kWh"),
                    "Uppskattad kostnad (kr)": st.column_config.NumberColumn(format="%.2f kr"),
                },
            )
