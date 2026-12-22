import streamlit as st

st.set_page_config(page_title="El – Eva o Torbjörn", layout="wide")

# Dölj den automatiska sidomenyn
st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"] { display: none; }
    </style>
    """,
    unsafe_allow_html=True,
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

# Sidomeny
with st.sidebar:
    st.markdown("## Eva o Torbjörn")
    if st.button("Startsida", use_container_width=True):
        st.switch_page("app.py")
    if st.button("Länkar", use_container_width=True):
        st.switch_page("pages/2_lankar.py")

# Högst upp på sidan
st.caption("Eva o Torbjörn")
st.title("Tolleröd – Energi & Laddning")
st.write("Välkomna till vår hemsida! Grunden är igång för Homey Pro, Homey Energy Dongle, Zaptec och Tibber.")

col1, col2, col3 = st.columns(3)
col1.metric("Husets effekt", "Väntar på data", "Homey Energy Dongle")
col2.metric("Zaptec laddare", "Väntar på data", "Status & effekt")
col3.metric("Aktuellt elpris", "Väntar på data", "Tibber")
