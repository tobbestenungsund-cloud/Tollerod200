import os
import streamlit as st


def visa_meny():
    # Dölj den automatiska sidomenyn och lägg in färger på huvudrubrikerna
    st.markdown(
        """
        <style>
        [data-testid="stSidebarNav"] { display: none; }

        /* Start - Blå */
        .st-key-meny_start button {
            background-color: #dbeafe !important;
            border: 1.5px solid #3b82f6 !important;
            color: #1e3a8a !important;
            font-weight: 600 !important;
        }
        .st-key-meny_start button:hover {
            background-color: #bfdbfe !important;
        }

        /* El (rullmeny) - Gul/Orange */
        .st-key-meny_el [data-testid="stExpander"] {
            background-color: #fef3c7 !important;
            border: 1.5px solid #f59e0b !important;
            border-radius: 8px !important;
        }
        .st-key-meny_el summary p {
            color: #92400e !important;
            font-weight: 600 !important;
        }

        /* Länkar - Lila */
        .st-key-meny_lankar button {
            background-color: #f3e8ff !important;
            border: 1.5px solid #a855f7 !important;
            color: #581c87 !important;
            font-weight: 600 !important;
        }
        .st-key-meny_lankar button:hover {
            background-color: #e9d5ff !important;
        }

        /* Ekonomi - Grön */
        .st-key-meny_ekonomi button {
            background-color: #dcfce7 !important;
            border: 1.5px solid #22c55e !important;
            color: #14532d !important;
            font-weight: 600 !important;
        }
        .st-key-meny_ekonomi button:hover {
            background-color: #bbf7d0 !important;
        }

        /* Mat - Röd/Korall */
        .st-key-meny_mat button {
            background-color: #fee2e2 !important;
            border: 1.5px solid #ef4444 !important;
            color: #7f1d1d !important;
            font-weight: 600 !important;
        }
        .st-key-meny_mat button:hover {
            background-color: #fecaca !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    nyckel_i_url = st.query_params.get("nyckel", "")
    har_nyckel = "tablet_key" in st.secrets and nyckel_i_url == st.secrets["tablet_key"]

    with st.sidebar:
        st.markdown("## Eva o Torbjörn")
        st.markdown("### Meny")

        if st.button("Start", key="meny_start", use_container_width=True):
            st.switch_page("app.py")

        with st.container(key="meny_el"):
            with st.expander("El", expanded=False):
                st.page_link("pages/1_el.py", label="Överblick")
                st.page_link("pages/1_1brytare.py", label="Brytare")
                st.page_link("pages/1_2samman.py", label="Sammanställning")

        if st.button("Länkar", key="meny_lankar", use_container_width=True):
            st.switch_page("pages/2_lankar.py")

        if st.button("Ekonomi", key="meny_ekonomi", use_container_width=True):
            if os.path.exists("pages/5_ekonomi.py"):
                st.switch_page("pages/5_ekonomi.py")
            else:
                st.error("Filen pages/5_ekonomi.py hittades inte i mappen pages/.")

        if st.button("Mat", key="meny_mat", use_container_width=True):
            if os.path.exists("pages/10_Mat.py"):
                st.switch_page("pages/10_Mat.py")
            else:
                st.error("Filen pages/10_Mat.py hittades inte i mappen pages/.")

        st.divider()

        if "app_password" in st.secrets and not har_nyckel:
            if st.button("Logga ut", use_container_width=True):
                st.session_state.authenticated = False
                st.rerun()
