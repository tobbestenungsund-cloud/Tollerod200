import streamlit as st

st.set_page_config(
    page_title="Eva o Torbjörn – Hemsida",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Lösenordsskydd via st.secrets
if "app_password" in st.secrets:
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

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

# Högst upp på sidan
st.caption("Eva o Torbjörn")
st.title("Tolleröd – Energi & Laddning")
st.write("Välkomna till vår hemsida! Grunden är igång för Homey Pro, Homey Energy Dongle, Zaptec och Tibber.")

# Meny till vänster (sidomeny)
with st.sidebar:
    st.markdown("## Eva o Torbjörn")
    st.markdown("### Meny")

    # Välj vy/program i menyn (eller använd multipage-filer i mappen `pages/`)
    sida = st.radio(
        "Gå till sida",
        ["Översikt (Energi & Laddning)", "Program & Verktyg"],
    )

    st.divider()
    st.markdown("**Fler sidor:** Lägg `.py`-filer i mappen `pages/` i repot så dyker de automatiskt upp i menyn till vänster.")

    if "app_password" in st.secrets:
        if st.button("Logga ut"):
            st.session_state.authenticated = False
            st.rerun()

if sida == "Översikt (Energi & Laddning)":
    col1, col2, col3 = st.columns(3)
    col1.metric("Husets effekt", "Väntar på data", "Homey Energy Dongle")
    col2.metric("Zaptec laddare", "Väntar på data", "Status & effekt")
    col3.metric("Aktuellt elpris", "Väntar på data", "Tibber")
else:
    st.subheader("Program & Verktyg")
    st.write("Här kan ni lägga länkar eller inbyggda verktyg till era olika program och sidor.")
    st.link_button("Öppna GitHub (Tollerod200)", "https://github.com/tobbestenungsund-cloud/Tollerod200")
