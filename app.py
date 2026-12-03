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
st.title("Startsida")
st.write("Välkomna till vår hemsida! Använd menyn till vänster för att hoppa till olika sidor och program.")

# Meny till vänster (sidomeny)
with st.sidebar:
    st.markdown("## Eva o Torbjörn")
    st.markdown("### Meny")

    if st.button("El", use_container_width=True):
        st.switch_page("pages/1_el.py")

    st.divider()

    if "app_password" in st.secrets:
        if st.button("Logga ut", use_container_width=True):
            st.session_state.authenticated = False
            st.rerun()
