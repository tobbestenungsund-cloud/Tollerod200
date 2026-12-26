import io
import streamlit as st
from datetime import date
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

st.set_page_config(page_title="Ekonomi – Eva o Torbjörn", layout="wide")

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

st.markdown(
    "<style>[data-testid='stSidebarNav'] { display: none; }</style>",
    unsafe_allow_html=True,
)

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
    if st.button("Ekonomi", use_container_width=True):
        st.switch_page("pages/5_ekonomi.py")

st.title("Ekonomi & Räkningar")

FOLDER_ID = "1PGa86Y4P1cISv2zOnCL4bE2o38EW3_u0"
DRIVE_URL = f"https://drive.google.com/drive/folders/{FOLDER_ID}?dmr=1&ec=wgc-drive-globalnav-goto"
st.link_button("Öppna fakturamappen i Google Drive", DRIVE_URL, use_container_width=True)

st.divider()


def get_drive_service():
    creds = service_account.Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=["https://www.googleapis.com/auth/drive.file"],
    )
    return build("drive", "v3", credentials=creds)


def ladda_upp_till_drive(fil, forfallodatum):
    service = get_drive_service()
    namn = f"{forfallodatum.isoformat()}_{fil.name}"
    media = MediaIoBaseUpload(
        io.BytesIO(fil.getvalue()),
        mimetype=fil.type or "application/octet-stream",
        resumable=False,
    )
    metadata = {"name": namn, "parents": [FOLDER_ID]}
    skapad = service.files().create(body=metadata, media_body=media, fields="id,name").execute()
    return skapad["name"]


if "fakturor" not in st.session_state:
    st.session_state.fakturor = []

tab_lagg_in, tab_oversikt = st.tabs(["Lägg in faktura", "Översikt (År & Månad)"])

with tab_lagg_in:
    uploaded_files = st.file_uploader(
        "Ladda upp faktura (PDF, JPG eller PNG)",
        type=["pdf", "jpg", "jpeg", "png"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        for i, f in enumerate(uploaded_files):
            with st.container(border=True):
                st.write(f"Vald fil: **{f.name}**")
                forfallodatum = st.date_input(
                    "Förfallodatum (när den ska vara betald)",
                    value=date.today(),
                    key=f"datum_{f.name}_{i}",
                )
                if st.button("Spara faktura", key=f"spara_{f.name}_{i}"):
                    try:
                        sparad_namn = ladda_upp_till_drive(f, forfallodatum)
                        st.session_state.fakturor.append({
                            "filnamn": sparad_namn,
                            "forfallodatum": forfallodatum,
                            "ar": forfallodatum.year,
                            "manad": forfallodatum.month,
                        })
                        st.success(f"Uppladdad till Drive: **{sparad_namn}**")
                    except Exception as e:
                        st.error(f"Kunde inte ladda upp: {e}")

with tab_oversikt:
    MANADER = [
        "Januari", "Februari", "Mars", "April", "Maj", "Juni",
        "Juli", "Augusti", "September", "Oktober", "November", "December",
    ]
    idag = date.today()
    ar_lista = list(range(2024, idag.year + 3))

    col1, col2 = st.columns(2)
    with col1:
        valt_ar = st.selectbox("Välj år", ar_lista, index=ar_lista.index(idag.year))
    with col2:
        vald_manad_namn = st.selectbox("Välj månad", MANADER, index=idag.month - 1)
    vald_manad = MANADER.index(vald_manad_namn) + 1

    filtrerade = [
        fak for fak in st.session_state.fakturor
        if fak["ar"] == valt_ar and fak["manad"] == vald_manad
    ]

    if filtrerade:
        for fak in sorted(filtrerade, key=lambda x: x["forfallodatum"]):
            st.write(f"**{fak['filnamn']}** — Förfallodatum: {fak['forfallodatum']}")
    else:
        st.write(f"Inga fakturor inlagda för {vald_manad_namn} {valt_ar}.")
