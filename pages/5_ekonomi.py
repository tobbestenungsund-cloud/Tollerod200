import io
import json
import re
from datetime import date
from pathlib import Path
import streamlit as st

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
    """
    <style>
    [data-testid='stSidebarNav'] { display: none; }
    .rad-betald {
        background-color: #d4edda;
        border-radius: 6px;
        padding: 6px 10px;
        margin-bottom: 4px;
    }
    .rad-obetald {
        padding: 6px 10px;
        margin-bottom: 4px;
    }
    </style>
    """,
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

DATA_PATH = Path("data/fakturor.json")
KONTON_PATH = Path("data/konton.json")
STANDARD_KONTON = ["Gemensamt konto", "Hushållskonto", "Sparkonto", "Kort / Autogiro"]

MANADER = [
    "Januari", "Februari", "Mars", "April", "Maj", "Juni",
    "Juli", "Augusti", "September", "Oktober", "November", "December",
]
MANAD_MAP = {
    "jan": 1, "januari": 1, "feb": 2, "februari": 2, "mar": 3, "mars": 3,
    "apr": 4, "april": 4, "maj": 5, "jun": 6, "juni": 6,
    "jul": 7, "juli": 7, "aug": 8, "augusti": 8, "sep": 9, "september": 9,
    "okt": 10, "oktober": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def las_konton():
    if not KONTON_PATH.exists():
        return list(STANDARD_KONTON)
    try:
        data = json.loads(KONTON_PATH.read_text(encoding="utf-8"))
        return data if data else list(STANDARD_KONTON)
    except Exception:
        return list(STANDARD_KONTON)


def spara_konton(konton):
    KONTON_PATH.parent.mkdir(parents=True, exist_ok=True)
    KONTON_PATH.write_text(json.dumps(konton, ensure_ascii=False, indent=2), encoding="utf-8")


def foresla_konto(avs_text, konton):
    t = (avs_text or "").lower()
    if any(k in t for k in ["kungälv", "tibber", "el", "vatten", "värme", "kommun", "sop", "fiber", "bredband"]):
        if "Hushållskonto" in konton:
            return "Hushållskonto"
    if any(k in t for k in ["bolån", "amortering", "ränta", "spar"]):
        if "Sparkonto" in konton:
            return "Sparkonto"
    return konton[0] if konton else ""


def las_fakturor():
    if not DATA_PATH.exists():
        return []
    try:
        return json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def spara_fakturor(poster):
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(poster, ensure_ascii=False, indent=2), encoding="utf-8")


def extrahera_sidor_pdf(data_bytes):
    try:
        import fitz
        doc = fitz.open(stream=data_bytes, filetype="pdf")
        return [page.get_text() or "" for page in doc]
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data_bytes))
        return [(p.extract_text() or "") for p in reader.pages]
    except Exception:
        return []


def _parse_kr(text_val):
    ren = re.sub(r"[\s\u00a0]", "", text_val).replace(",", ".")
    try:
        return float(ren)
    except Exception:
        return 0.0


def _tolka_belopp(sida1_text, full_text):
    for block in (sida1_text, full_text):
        rader = [re.sub(r"\s+", " ", r).strip() for r in block.splitlines() if r.strip()]
        for i, rad in enumerate(rader):
            if re.search(r"\bsumma\b", rad, re.I):
                kandidat_text = " ".join(rader[i:i + 4])
                m = re.findall(r"(\d[\d\s\u00a0]*,\d{2})\s*kr", kandidat_text, re.I)
                for tal in reversed(m):
                    val = _parse_kr(tal)
                    if val > 0:
                        return val
    return 0.0


def tolka_faktura(fil):
    raw = fil.getvalue()
    sidor = extrahera_sidor_pdf(raw) if fil.name.lower().endswith(".pdf") else []
    sida1 = sidor[0] if sidor else ""
    text = "\n".join(sidor)
    t_norm = re.sub(r"\s+", " ", text)

    avs = ""
    for namn in ["Kungälv Energi AB", "Kungälv energi", "Tibber", "Telia", "Vattenfall"]:
        if re.search(re.escape(namn), t_norm, re.I):
            avs = "Kungälv Energi AB" if "kungälv" in namn.lower() else namn
            break
    if not avs:
        for rad in [r.strip() for r in text.splitlines() if r.strip()][:8]:
            if len(rad) >= 3 and not re.search(r"(faktura|ocr|sid\.|datum|org\.?\s*nr|elnät|bredband|\d+[,.]\d{2})", rad, re.I):
                avs = rad[:80]
                break

    forfall = date.today()
    m_iso = re.search(r"(?:senast|förfallodatum)[^\d]{0,35}(20\d{2}-\d{2}-\d{2})", t_norm, re.I)
    m_sv = re.search(r"(\d{1,2})\s+(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)[a-z]*\s+(20\d{2})", t_norm, re.I)
    if m_iso:
        forfall = date.fromisoformat(m_iso.group(1))
    elif m_sv:
        forfall = date(int(m_sv.group(3)), MANAD_MAP[m_sv.group(2).lower()], int(m_sv.group(1)))

    belopp = _tolka_belopp(sida1, text)

    bankgiro = ""
    m_bg = re.search(r"(?:bankgiro(?:nr)?|till bankgironr)[^\d]{0,25}(\d{3,4}[-\s]?\d{4})", t_norm, re.I)
    if m_bg:
        bankgiro = re.sub(r"\s+", "", m_bg.group(1))

    ocr = ""
    m_ocr = re.search(r"ocr(?:-nummer)?[^\d]{0,20}(\d{5,20})", t_norm, re.I)
    if m_ocr:
        ocr = m_ocr.group(1)

    return avs, forfall, belopp, bankgiro, ocr


KONTON = las_konton()
idag = date.today()
ar_val = list(range(idag.year - 1, idag.year + 4))

st.divider()
tab_lagg_in, tab_oversikt, tab_konton = st.tabs(["Lägg in faktura", "Översikt (År & Månad)", "Konton"])

with tab_lagg_in:
    p1, p2 = st.columns(2)
    with p1:
        in_ar = st.selectbox("Bokföringsår", ar_val, index=ar_val.index(idag.year), key="in_ar")
    with p2:
        in_manad_namn = st.selectbox("Bokföringsmånad", MANADER, index=idag.month - 1, key="in_manad")
    in_manad = MANADER.index(in_manad_namn) + 1

    uploaded_files = st.file_uploader(
        "Ladda upp faktura (PDF, JPG eller PNG)",
        type=["pdf", "jpg", "jpeg", "png"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        for i, f in enumerate(uploaded_files):
            avs_auto, datum_auto, belopp_auto, bg_auto, ocr_auto = tolka_faktura(f)
            konto_auto = foresla_konto(avs_auto, KONTON)
            c1, c2, c3, c4, c5, c6, c7 = st.columns([1.8, 1.1, 1.0, 1.3, 1.0, 1.2, 0.8])
            with c1:
                avs = st.text_input("Avsändare", value=avs_auto, key=f"avs_{f.name}_{i}")
            with c2:
                forfall = st.date_input("Förfallodatum", value=datum_auto, key=f"dat_{f.name}_{i}")
            with c3:
                belopp = st.number_input("Belopp (kr)", min_value=0.0, step=1.0, value=float(belopp_auto), key=f"bel_{f.name}_{i}")
            with c4:
                konto_idx = KONTON.index(konto_auto) if konto_auto in KONTON else 0
                konto = st.selectbox("Konto", KONTON, index=konto_idx, key=f"kon_{f.name}_{i}")
            with c5:
                bankgiro = st.text_input("Bankgiro", value=bg_auto, key=f"bg_{f.name}_{i}")
            with c6:
                ocr = st.text_input("OCR", value=ocr_auto, key=f"ocr_{f.name}_{i}")
            with c7:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                if st.button("Spara", key=f"save_{f.name}_{i}", use_container_width=True):
                    poster = las_fakturor()
                    poster.append({
                        "filnamn": f"{forfall.isoformat()}_{f.name}",
                        "avs": avs.strip() or "Okänd",
                        "forfallodatum": forfall.isoformat(),
                        "ar": in_ar,
                        "manad": in_manad,
                        "belopp": float(belopp),
                        "konto": konto,
                        "bankgiro": bankgiro.strip(),
                        "ocr": ocr.strip(),
                        "betald": False,
                    })
                    spara_fakturor(poster)
                    st.toast(f"Sparad i {in_manad_namn} {in_ar}")

    m1, m2, m3, m4, m5, m6, m7 = st.columns([1.8, 1.1, 1.0, 1.3, 1.0, 1.2, 0.8])
    with m1:
        man_avs = st.text_input("Avsändare", key="man_avs")
    with m2:
        man_forfall = st.date_input("Förfallodatum", value=idag, key="man_dat")
    with m3:
        man_belopp = st.number_input("Belopp (kr)", min_value=0.0, step=1.0, value=0.0, key="man_bel")
    with m4:
        man_konto = st.selectbox("Konto", KONTON, key="man_kon")
    with m5:
        man_bg = st.text_input("Bankgiro", key="man_bg")
    with m6:
        man_ocr = st.text_input("OCR", key="man_ocr")
    with m7:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Spara", key="man_save", use_container_width=True):
            poster = las_fakturor()
            poster.append({
                "filnamn": f"{man_forfall.isoformat()}_manuell",
                "avs": man_avs.strip() or "Okänd",
                "forfallodatum": man_forfall.isoformat(),
                "ar": in_ar,
                "manad": in_manad,
                "belopp": float(man_belopp),
                "konto": man_konto,
                "bankgiro": man_bg.strip(),
                "ocr": man_ocr.strip(),
                "betald": False,
            })
            spara_fakturor(poster)
            st.toast(f"Sparad i {in_manad_namn} {in_ar}")

with tab_oversikt:
    poster = las_fakturor()
    ar_lista = sorted({p["ar"] for p in poster} | {idag.year, idag.year + 1})

    c1, c2 = st.columns(2)
    with c1:
        valt_ar = st.selectbox("År", ar_lista, index=ar_lista.index(idag.year))
    with c2:
        vald_manad_namn = st.selectbox("Månad", MANADER, index=idag.month - 1)
    vald_manad = MANADER.index(vald_manad_namn) + 1

    rad_lista = [p for p in poster if p["ar"] == valt_ar and p["manad"] == vald_manad]
    total_kr = sum(float(p.get("belopp", 0.0)) for p in rad_lista)
    st.metric(f"Summa {vald_manad_namn} {valt_ar}", f"{total_kr:,.2f} kr".replace(",", " "))

    if rad_lista:
        for idx, p in enumerate(sorted(rad_lista, key=lambda x: x["forfallodatum"])):
            ar_betald = bool(p.get("betald", False))
            klass = "rad-betald" if ar_betald else "rad-obetald"
            st.markdown(f"<div class='{klass}'>", unsafe_allow_html=True)
            col_a, col_b, col_c, col_d, col_e, col_f = st.columns([2.6, 1.4, 1.4, 1.4, 1.4, 0.9])
            col_a.write(f"**{p['avs']}** — {p['filnamn']}")
            col_b.write(f"Förfaller: {p['forfallodatum']}")
            col_c.write(f"{float(p.get('belopp', 0.0)):,.2f} kr".replace(",", " "))
            col_d.write(f"BG: {p.get('bankgiro') or '-'}")
            col_e.write(p.get("konto", "Gemensamt konto"))
            betald = col_f.checkbox("Betald", value=ar_betald, key=f"bet_{valt_ar}_{vald_manad}_{idx}_{p['filnamn']}")
            st.markdown("</div>", unsafe_allow_html=True)
            if betald != ar_betald:
                for item in poster:
                    if item == p:
                        item["betald"] = betald
                spara_fakturor(poster)
                st.rerun()
    else:
        st.write(f"Inga fakturor sparade för {vald_manad_namn} {valt_ar}.")

with tab_konton:
    ny1, ny2 = st.columns([3, 1])
    with ny1:
        nytt_konto = st.text_input("Nytt kontonamn", key="nytt_konto_input")
    with ny2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Lägg till konto", use_container_width=True):
            namn = nytt_konto.strip()
            if namn and namn not in KONTON:
                KONTON.append(namn)
                spara_konton(KONTON)
                st.rerun()
            elif namn in KONTON:
                st.warning("Kontot finns redan.")

    st.divider()
    st.session_state.setdefault("bekrafta_ta_bort", None)

    for i, k in enumerate(KONTON):
        kc1, kc2 = st.columns([4, 1])
        kc1.write(f"**{k}**")
        if kc2.button("Ta bort", key=f"del_konto_{i}", use_container_width=True):
            if len(KONTON) <= 1:
                st.warning("Minst ett konto måste finnas.")
            else:
                st.session_state.bekrafta_ta_bort = k

        if st.session_state.bekrafta_ta_bort == k:
            b1, b2, b3 = st.columns([3, 1, 1])
            b1.warning(f"Är du säker på att du vill ta bort **{k}**?")
            if b2.button("Ja, ta bort", key=f"ja_del_{i}", use_container_width=True):
                KONTON.remove(k)
                spara_konton(KONTON)
                st.session_state.bekrafta_ta_bort = None
                st.rerun()
            if b3.button("Avbryt", key=f"nej_del_{i}", use_container_width=True):
                st.session_state.bekrafta_ta_bort = None
                st.rerun()
