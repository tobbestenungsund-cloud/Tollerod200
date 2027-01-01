import os
import streamlit as st

st.set_page_config(
    page_title="Eva o Torbjörn",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dölj den automatiska sidomenyn (app, el, lankar, ekonomi)
st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"] { display: none; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Nyckellås via query_params + st.secrets (för plattan utan utloggning)
nyckel_i_url = st.query_params.get("nyckel", "")
har_nyckel = "tablet_key" in st.secrets and nyckel_i_url == st.secrets["tablet_key"]

if not har_nyckel and "app_password" in st.secrets:
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.markdown(
            """
            <div style="text-align: center; padding-top: 1rem; padding-bottom: 0.5rem;">
                <span style="font-family: Georgia, 'Times New Roman', serif; font-size: 2.3rem; font-weight: 600; color: #1f2937; letter-spacing: 0.04em;">
                    Eva o Torbjörn
                </span>
            </div>
            """,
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

# Snyggare stil på "Eva o Torbjörn" högst upp i mitten
st.markdown(
    """
    <div style="text-align: center; padding-top: 0.6rem; padding-bottom: 1.2rem;">
        <h1 style="
            font-family: Georgia, 'Times New Roman', serif;
            font-size: 3.3rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            color: #1f2937;
            margin: 0;
        ">
            Eva o Torbjörn
        </h1>
        <div style="
            width: 110px;
            height: 2px;
            background: linear-gradient(90deg, transparent, #9ca3af, transparent);
            margin: 0.65rem auto 0 auto;
        "></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Centrerad bild med mjuk ram
bild_sokvag = "pages/dji_fly_20251231_132952_303_1767184219133_photo_optimized.jpg"
_, mitt_kol, _ = st.columns([1, 2.2, 1])
with mitt_kol:
    if os.path.exists(bild_sokvag):
        st.markdown(
            """
            <style>
            div[data-testid="stImage"] img {
                border-radius: 14px;
                box-shadow: 0 10px 28px rgba(0, 0, 0, 0.12);
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        st.image(bild_sokvag, use_container_width=True)
    else:
        st.info("Startbilden hittades inte ännu.")

# Meny till vänster (sidomeny)
with st.sidebar:
    st.markdown("## Eva o Torbjörn")
    st.markdown("### Meny")

    if st.button("El", use_container_width=True):
        st.switch_page("pages/1_el.py")

    if st.button("Länkar", use_container_width=True):
        st.switch_page("pages/2_lankar.py")

    if st.button("Ekonomi", use_container_width=True):
        if os.path.exists("pages/5_ekonomi.py"):
            st.switch_page("pages/5_ekonomi.py")
        else:
            st.error("Filen pages/5_ekonomi.py hittades inte i mappen pages/.")

    st.divider()

    if "app_password" in st.secrets and not har_nyckel:
        if st.button("Logga ut", use_container_width=True):
            st.session_state.authenticated = False
            st.rerun()
