import streamlit as st

st.set_page_config(page_title="Tolleröd – Energi & Laddning", layout="wide")

# Enkelt lösenordsskydd via st.secrets (kan ställas in på Streamlit Cloud)
if "app_password" in st.secrets:
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.title("Logga in")
        pwd = st.text_input("Lösenord", type="password")
        if st.button("Logga in"):
            if pwd == st.secrets["app_password"]:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Fel lösenord.")
        st.stop()

st.title("Tolleröd – Energi & Laddning")
st.write("Välkomna! Grunden är igång för Homey Pro, Homey Energy Dongle, Zaptec och Tibber.")

col1, col2, col3 = st.columns(3)
col1.metric("Husets effekt", "Väntar på data", "Homey Energy Dongle")
col2.metric("Zaptec laddare", "Väntar på data", "Status & effekt")
col3.metric("Aktuellt elpris", "Väntar på data", "Tibber")
