import importlib.util
import streamlit as st

st.set_page_config(page_title="Länkar – Eva o Torbjörn", layout="wide")

# Ladda gemensam meny från pages/0_meny.py
spec = importlib.util.spec_from_file_location("meny", "pages/0_meny.py")
meny_modul = importlib.util.module_from_spec(spec)
spec.loader.exec_module(meny_modul)

if "app_user" in st.secrets and "app_password" in st.secrets:
    st.session_state.setdefault("authenticated", False)

    if not st.session_state.authenticated:
        st.markdown("### Eva o Torbjörn")
        st.title("Logga in")
        user = st.text_input("Användarnamn")
        pwd = st.text_input("Lösenord", type="password")
        if st.button("Logga in"):
            if user == st.secrets["app_user"] and pwd == st.secrets["app_password"]:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Fel användarnamn eller lösenord.")
        st.stop()

meny_modul.visa_meny()

st.caption("Eva o Torbjörn")
st.title("Länkar")
st.write("Snabbgenvägar till våra gemensamma sidor och anteckningar.")
st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.markdown(
            """
            <div style="text-align: center; padding: 0.6rem 0 0.4rem 0;">
                <svg width="64" height="64" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
                    <rect x="14" y="6" width="42" height="52" rx="6" fill="#9332bf"/>
                    <rect x="46" y="14" width="10" height="8" rx="1" fill="#b455df"/>
                    <rect x="46" y="26" width="10" height="8" rx="1" fill="#a240ce"/>
                    <rect x="46" y="38" width="10" height="8" rx="1" fill="#7719aa"/>
                    <rect x="6" y="16" width="32" height="32" rx="5" fill="#7719aa"/>
                    <text x="22" y="39" font-family="Arial, sans-serif" font-size="21" font-weight="bold" fill="#ffffff" text-anchor="middle">N</text>
                </svg>
                <h3 style="margin: 0.5rem 0 0.2rem 0;">OneNote</h3>
                <p style="font-size: 0.9rem; color: #6b7280; margin-bottom: 0.8rem;">Våra gemensamma anteckningar</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        onenote_url = st.secrets.get("onenote_url", "https://onedrive.live.com/")
        st.link_button("Öppna OneNote", onenote_url, use_container_width=True)
