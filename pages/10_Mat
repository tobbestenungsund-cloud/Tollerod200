import importlib.util
import json
import os
import uuid
import streamlit as st

st.set_page_config(
    page_title="Eva o Torbjörn – Mat & Recept",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ladda menyfunktionen från pages/0_meny.py
spec = importlib.util.spec_from_file_location("meny", "pages/0_meny.py")
meny_modul = importlib.util.module_from_spec(spec)
spec.loader.exec_module(meny_modul)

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

# Visa den gemensamma menyn
meny_modul.visa_meny()

# Lagring av recept
DATA_FIL = "data/recept.json"


def ladda_recept() -> list[dict]:
    if not os.path.exists(DATA_FIL):
        return []
    try:
        with open(DATA_FIL, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def spara_recept(recept_lista: list[dict]) -> None:
    os.makedirs(os.path.dirname(DATA_FIL), exist_ok=True)
    with open(DATA_FIL, "w", encoding="utf-8") as f:
        json.dump(recept_lista, f, ensure_ascii=False, indent=2)


st.title("Mat & Recept")

recept = ladda_recept()

flik_visa, flik_nytt = st.tabs(["Sparade recept", "Lägg till recept"])

with flik_nytt:
    with st.form("nytt_recept_form", clear_on_submit=True):
        titel = st.text_input("Namn på rätten")
        col1, col2, col3 = st.columns(3)
        with col1:
            kategori = st.selectbox(
                "Kategori",
                ["Vardagsmat", "Helg", "Fisk & skaldjur", "Grill", "Soppa", "Efterrätt", "Övrigt"],
            )
        with col2:
            portioner = st.number_input("Portioner", min_value=1, max_value=24, value=4)
        with col3:
            tid_min = st.number_input("Tid (minuter)", min_value=0, max_value=600, value=30)

        ingredienser = st.text_area("Ingredienser (en per rad)", height=150)
        instruktioner = st.text_area("Gör så här", height=180)
        anteckning = st.text_input("Anteckning (valfritt)")

        skickat = st.form_submit_button("Spara recept")
        if skickat:
            if not titel.strip():
                st.error("Skriv ett namn på rätten.")
            else:
                nytt = {
                    "id": str(uuid.uuid4()),
                    "titel": titel.strip(),
                    "kategori": kategori,
                    "portioner": int(portioner),
                    "tid_min": int(tid_min),
                    "ingredienser": [r.strip() for r in ingredienser.splitlines() if r.strip()],
                    "instruktioner": instruktioner.strip(),
                    "anteckning": anteckning.strip(),
                }
                recept.insert(0, nytt)
                spara_recept(recept)
                st.success(f"Sparade '{nytt['titel']}'.")
                st.rerun()

with flik_visa:
    if not recept:
        st.info("Inga recept sparade ännu. Gå till fliken 'Lägg till recept'.")
    else:
        col_sok, col_kat = st.columns([2, 1])
        with col_sok:
            sok = st.text_input("Sök recept eller ingrediens").strip().lower()
        with col_kat:
            kategorier = ["Alla"] + sorted({r.get("kategori", "Övrigt") for r in recept})
            vald_kat = st.selectbox("Filtrera kategori", kategorier)

        filtrerade = []
        for r in recept:
            if vald_kat != "Alla" and r.get("kategori") != vald_kat:
                continue
            text_blob = " ".join(
                [
                    r.get("titel", ""),
                    r.get("anteckning", ""),
                    r.get("instruktioner", ""),
                    " ".join(r.get("ingredienser", [])),
                ]
            ).lower()
            if sok and sok not in text_blob:
                continue
            filtrerade.append(r)

        if not filtrerade:
            st.warning("Inga recept matchar filtret.")
        else:
            for r in filtrerade:
                rubrik = f"{r['titel']}  •  {r.get('kategori', 'Övrigt')}  •  {r.get('portioner', 4)} port  •  {r.get('tid_min', 0)} min"
                with st.expander(rubrik):
                    if r.get("anteckning"):
                        st.caption(r["anteckning"])

                    col_ing, col_steg = st.columns([1, 1.5])
                    with col_ing:
                        st.markdown("**Ingredienser**")
                        for rad in r.get("ingredienser", []):
                            st.markdown(f"- {rad}")
                    with col_steg:
                        st.markdown("**Gör så här**")
                        st.write(r.get("instruktioner", ""))

                    if st.button("Ta bort recept", key=f"del_{r['id']}"):
                        ny_lista = [x for x in recept if x["id"] != r["id"]]
                        spara_recept(ny_lista)
                        st.rerun()
