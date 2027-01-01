import os
import streamlit as st


def visa_meny():
    # Dölj den automatiska sidomenyn
    st.markdown(
        """
        <style>
        [data-testid="stSidebarNav"] { display: none; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    nyckel_i_url = st.query_params.get("nyckel", "")
    har_nyckel = "tablet_key" in st.secrets and nyckel_i_url == st.secrets["tablet_key"]

    st.session_state.setdefault("el_meny_oppen", False)

    with st.sidebar:
        st.markdown("## Eva o Torbjörn")
        st.markdown("### Meny")

        if st.button("Start", use_container_width=True):
            st.session_state.el_meny_oppen = False
            st.switch_page("app.py")

        if st.button("El", use_container_width=True):
            st.session_state.el_meny_oppen = not st.session_state.el_meny_oppen
            st.switch_page("pages/1_el.py")

        if st.session_state.el_meny_oppen:
            col_tom, col_under = st.columns([0.16, 0.84])
            with col_under:
                if st.button("Brytare", use_container_width=True):
                    st.switch_page("pages/1_1brytare.py")
                if st.button("Sammanställning", use_container_width=True):
                    st.switch_page("pages/1_2samman.py")

        if st.button("Länkar", use_container_width=True):
            st.session_state.el_meny_oppen = False
            st.switch_page("pages/2_lankar.py")

        if st.button("Ekonomi", use_container_width=True):
            st.session_state.el_meny_oppen = False
            if os.path.exists("pages/5_ekonomi.py"):
                st.switch_page("pages/5_ekonomi.py")
            else:
                st.error("Filen pages/5_ekonomi.py hittades inte i mappen pages/.")

        st.divider()

        if "app_password" in st.secrets and not har_nyckel:
            if st.button("Logga ut", use_container_width=True):
                st.session_state.authenticated = False
                st.rerun()
