import os
import streamlit as st

st.set_page_config(
    page_title="Eva o Torbjörn",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Lösenordsskydd via st.secrets
if "app_password" in st.secrets:
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.markdown(
            "<h2 style='text-align: center; margin-bottom: 0.2rem;'>Eva o Torbjörn</h2>",
            unsafe_allow_html=True,
        )
        col_l, col_m, col_r = st.columns([1, 1.4, 1])
        with col_m:
            st.subheader("Logga in")
            pwd = st.text_input("Lösenord", type="password")
            if st.button("Logga in", use_container_width=True):
                if pwd == st.secrets["app_password"]:
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("Fel lösenord.")
        st.stop()

# Snygg rubrik högst upp i mitten
st.markdown(
    """
    <div style="text-align: center; padding-top: 0.5rem; padding-bottom: 0.8rem;">
        <div style="font-size: 0.9rem; letter-spacing: 0.16em; text-transform: uppercase; color: #6c757d;">
            Välkomna till vår hemsida
        </div>
        <h1 style="font-size: 3rem; font-weight: 700; margin: 0.2rem 0 0.4rem 0;">
            Eva o Torbjörn
        </h1>
        <div style="font-size: 1.05rem; color: #555;">
            Tolleröd · Energi, laddning &amp; gemensamma sidor
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Centrerad bild
bild_sokvag = "pages/dji_fly_20251231_132952_303_1767184219133_photo_optimized.jpg"
_, mitt_kol, _ = st.columns([1, 2.2, 1])
with mitt_kol:
    if os.path.exists(bild_sokvag):
        st.image(bild_sokvag, use_container_width=True)
    else:
        st.info("Startbilden hittades inte ännu.")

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
