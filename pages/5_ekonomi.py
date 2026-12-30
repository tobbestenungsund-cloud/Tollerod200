import io
import json
import re
from datetime import date
from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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

    .block-container { padding-top: 1.2rem; padding-bottom: 1.5rem; }
    .faktura-rad {
        padding: 3px 8px;
        border-radius: 5px;
        line-height: 1.25;
        margin-bottom: 2px;
    }
    .rad-betald { background-color: #d4edda; }
    .rad-obetald { background-color: transparent; }

    .faktura-rad .stButton > button,
    .faktura-rad .stCheckbox {
        margin-top: 0 !important;
        margin-bottom: 0 !important;
        padding-top: 0.1rem !important;
        padding-bottom: 0.1rem !important;
        min-height: 1.8rem !important;
    }
    .faktura-rad p { margin: 0 !important; font-size: 0.92rem; }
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
LIKVIDER_PATH = Path("data/likvider.json")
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


def markera_period_gron(token: str):
    components.html(
        f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            const markers = doc.querySelectorAll('[data-period-token="{token}"]');
            markers.forEach(m => {{
                const box = m.closest('[data-testid="stVerticalBlockBorderWrapper"]') || m.parentElement?.parentElement;
                if (box) {{
                    box.style.backgroundColor = '#e6f4ea';
                    box.style.borderColor = '#6fbf73';
                    box.style.borderWidth = '2px';
                    box.style.borderRadius = '8px';
                }}
            }});
        }})();
        </script>
        """,
        height=0,
    )


def period_rad(box_key, cols_spec, labels, options_list, indices, keys):
    token = keys[0]
    try:
        box = st.container(border=True, key=f"period_box_{box_key}")
    except TypeError:
        box = st.container(border=True)
    with box:
        st.markdown(f'<div data-period-token="{token}" style="height:0;overflow:hidden;"></div>', unsafe_allow_html=True)
        cols = st.columns(cols_spec)
        vals = []
        for col, lbl, opts, idx, key in zip(cols, labels, options_list, indices, keys):
            with col:
                vals.append(st.selectbox(lbl, opts, index=idx, key=key))
    markera_period_gron(token)
    return vals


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


def las_likvider():
    if not LIKVIDER_PATH.exists():
        return {}
    try:
        return json.loads(LIKVIDER_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def spara_likvider(data):
    LIKVIDER_PATH.parent.mkdir(parents=True, exist_ok=True)
    LIKVIDER_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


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


def visa_fakturor_lista(poster, ar_val, manad_val, ar_lista, konton, scope):
    rad_par = [(i, p) for i, p in enumerate(poster) if p["ar"] == ar_val and p["manad"] == manad_val]
    rad_par.sort(key=lambda pair: pair[1]["forfallodatum"])

    total_kr = sum(float(p.get("belopp", 0.0)) for _, p in rad_par)

    st.session_state.setdefault("redigera_nyckel", None)
    st.session_state.setdefault("bekrafta_radera_nyckel", None)

    if not rad_par:
        st.write(f"Inga fakturor sparade för {MANADER[manad_val - 1]} {ar_val}.")
        return

    for real_idx, p in rad_par:
        nyckel = f"{scope}_{real_idx}"
        ar_betald = bool(p.get("betald", False))
        klass = "faktura-rad rad-betald" if ar_betald else "faktura-rad rad-obetald"

        st.markdown(f"<div class='{klass}'>", unsafe_allow_html=True)
        col_a, col_b, col_c, col_d, col_e, col_f, col_g, col_h = st.columns([2.6, 1.2, 1.1, 1.1, 1.2, 0.75, 0.65, 0.75])
        col_a.write(f"**{p['avs']}** — {p['filnamn']}")
        col_b.write(f"{p['forfallodatum']}")
        col_c.write(f"{float(p.get('belopp', 0.0)):,.2f} kr".replace(",", " "))
        col_d.write(f"BG: {p.get('bankgiro') or '-'}")
        col_e.write(p.get("konto", "Gemensamt konto"))
        betald = col_f.checkbox("Betald", value=ar_betald, key=f"bet_{nyckel}_{ar_val}_{manad_val}")
        if col_g.button("Ändra", key=f"edit_{nyckel}_{ar_val}_{manad_val}", use_container_width=True):
            st.session_state.redigera_nyckel = None if st.session_state.redigera_nyckel == real_idx else real_idx
            st.rerun()
        if col_h.button("Ta bort", key=f"del_{nyckel}_{ar_val}_{manad_val}", use_container_width=True):
            st.session_state.bekrafta_radera_nyckel = real_idx
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

        if betald != ar_betald:
            poster[real_idx]["betald"] = betald
            spara_fakturor(poster)
            st.rerun()

        if st.session_state.bekrafta_radera_nyckel == real_idx:
            r1, r2, r3 = st.columns([3, 1, 1])
            r1.warning(f"Ta bort **{p['avs']}** ({p['forfallodatum']})?")
            if r2.button("Ja", key=f"ja_rad_{nyckel}", use_container_width=True):
                poster.pop(real_idx)
                spara_fakturor(poster)
                st.session_state.bekrafta_radera_nyckel = None
                if st.session_state.redigera_nyckel == real_idx:
                    st.session_state.redigera_nyckel = None
                st.rerun()
            if r3.button("Nej", key=f"nej_rad_{nyckel}", use_container_width=True):
                st.session_state.bekrafta_radera_nyckel = None
                st.rerun()

        if st.session_state.redigera_nyckel == real_idx:
            e1, e2, e3, e4, e5, e6, e7, e8 = st.columns([1.8, 1.0, 1.0, 1.2, 1.0, 1.0, 0.8, 0.8])
            ny_avs = e1.text_input("Avsändare", value=p.get("avs", ""), key=f"e_avs_{nyckel}")
            ny_ar = e2.selectbox("År", ar_lista, index=ar_lista.index(p["ar"]) if p["ar"] in ar_lista else 0, key=f"e_ar_{nyckel}")
            ny_man = e3.selectbox("Månad", MANADER, index=p["manad"] - 1, key=f"e_man_{nyckel}")
            ny_dat = e4.date_input("Förfall", value=date.fromisoformat(p["forfallodatum"]), key=f"e_dat_{nyckel}")
            ny_bel = e5.number_input("Belopp", min_value=0.0, step=1.0, value=float(p.get("belopp", 0.0)), key=f"e_bel_{nyckel}")
            konto_val = p.get("konto", konton[0])
            konto_options = konton if konto_val in konton else [konto_val] + konton
            ny_kon = e6.selectbox("Konto", konto_options, index=konto_options.index(konto_val), key=f"e_kon_{nyckel}")
            ny_bg = e7.text_input("BG", value=p.get("bankgiro", ""), key=f"e_bg_{nyckel}")
            ny_ocr = e8.text_input("OCR", value=p.get("ocr", ""), key=f"e_ocr_{nyckel}")

            s1, s2 = st.columns([1, 1])
            if s1.button("Spara ändring", key=f"save_edit_{nyckel}", use_container_width=True):
                poster[real_idx].update({
                    "avs": ny_avs.strip() or "Okänd",
                    "ar": ny_ar,
                    "manad": MANADER.index(ny_man) + 1,
                    "forfallodatum": ny_dat.isoformat(),
                    "belopp": float(ny_bel),
                    "konto": ny_kon,
                    "bankgiro": ny_bg.strip(),
                    "ocr": ny_ocr.strip(),
                })
                spara_fakturor(poster)
                st.session_state.redigera_nyckel = None
                st.rerun()
            if s2.button("Avbryt", key=f"cancel_edit_{nyckel}", use_container_width=True):
                st.session_state.redigera_nyckel = None
                st.rerun()

    st.markdown(
        f"**Summa utgifter ({MANADER[manad_val - 1]} {ar_val}):** {total_kr:,.2f} kr".replace(",", " ")
    )


KONTON = las_konton()
idag = date.today()
ar_val = list(range(idag.year - 1, idag.year + 4))
poster_alla = las_fakturor()
ar_lista = sorted({p["ar"] for p in poster_alla} | set(ar_val))

st.divider()
tab_lagg_in, tab_oversikt, tab_diagram, tab_hjul, tab_likvider, tab_konton = st.tabs([
    "Lägg in faktura",
    "Översikt (År & Månad)",
    "Kontodiagram",
    "Kostnadshjul",
    "Likvider",
    "Konton",
])

with tab_lagg_in:
    in_ar, in_manad_namn = period_rad(
        "in",
        [1, 1],
        ["Bokföringsår", "Bokföringsmånad"],
        [ar_lista, MANADER],
        [ar_lista.index(idag.year), idag.month - 1],
        ["in_ar", "in_manad"],
    )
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
                    st.rerun()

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
            st.rerun()

    st.divider()
    visa_fakturor_lista(las_fakturor(), in_ar, in_manad, ar_lista, KONTON, scope="in")

with tab_oversikt:
    poster = las_fakturor()
    ov_ar_lista = sorted({p["ar"] for p in poster} | {idag.year, idag.year + 1})

    valt_ar, vald_manad_namn = period_rad(
        "ov",
        [1, 1],
        ["År", "Månad"],
        [ov_ar_lista, MANADER],
        [ov_ar_lista.index(idag.year), idag.month - 1],
        ["ov_ar", "ov_man"],
    )
    vald_manad = MANADER.index(vald_manad_namn) + 1

    visa_fakturor_lista(poster, valt_ar, vald_manad, ar_lista, KONTON, scope="ov")

with tab_diagram:
    poster = las_fakturor()
    diag_ar_lista = sorted({p["ar"] for p in poster} | {idag.year})
    konto_val_lista = ["Alla konton"] + KONTON

    diag_ar, diag_lage, diag_konto = period_rad(
        "diag",
        [1, 1, 1],
        ["År", "Visa", "Konto"],
        [diag_ar_lista, ["Hela året (per månad)", "En månad"], konto_val_lista],
        [diag_ar_lista.index(idag.year), 0, 0],
        ["diag_ar", "diag_lage", "diag_konto"],
    )

    if diag_lage == "En månad":
        (vald_m_namn,) = period_rad(
            "diag_m",
            [1],
            ["Månad"],
            [MANADER],
            [idag.month - 1],
            ["diag_man"],
        )
        vald_m = MANADER.index(vald_m_namn) + 1
    else:
        vald_m = None

    filtrerade = [p for p in poster if p["ar"] == diag_ar]
    if diag_konto != "Alla konton":
        filtrerade = [p for p in filtrerade if p.get("konto") == diag_konto]
    if vald_m is not None:
        filtrerade = [p for p in filtrerade if p["manad"] == vald_m]

    if filtrerade:
        df = pd.DataFrame(filtrerade)
        if vald_m is not None:
            df_k = df.groupby("konto", as_index=False)["belopp"].sum()
            st.bar_chart(df_k.set_index("konto")["belopp"])
        else:
            df["Månad"] = df["manad"].map(lambda m: MANADER[m - 1])
            piv = df.pivot_table(index="Månad", columns="konto", values="belopp", aggfunc="sum", fill_value=0.0)
            piv = piv.reindex([m for m in MANADER if m in piv.index])
            st.bar_chart(piv)
    else:
        st.write("Ingen data för valt urval.")

with tab_hjul:
    poster = las_fakturor()
    h_ar_lista = sorted({p["ar"] for p in poster} | {idag.year})

    h_ar, h_man_val, h_grupp = period_rad(
        "hjul",
        [1, 1, 1],
        ["År", "Månad", "Fördela på"],
        [h_ar_lista, ["Hela året"] + MANADER, ["Avsändare", "Konto"]],
        [h_ar_lista.index(idag.year), 0, 0],
        ["h_ar", "h_man", "h_grupp"],
    )

    filtrerade = [p for p in poster if p["ar"] == h_ar]
    if h_man_val != "Hela året":
        m_nr = MANADER.index(h_man_val) + 1
        filtrerade = [p for p in filtrerade if p["manad"] == m_nr]

    if filtrerade:
        df_h = pd.DataFrame(filtrerade)
        kol = "avs" if h_grupp == "Avsändare" else "konto"
        agg = df_h.groupby(kol, as_index=False)["belopp"].sum().sort_values("belopp", ascending=False)
        try:
            import altair as alt
            chart = (
                alt.Chart(agg)
                .mark_arc(innerRadius=60)
                .encode(
                    theta=alt.Theta("belopp:Q", title="Belopp (kr)"),
                    color=alt.Color(f"{kol}:N", title=h_grupp),
                    tooltip=[kol, alt.Tooltip("belopp:Q", format=",.2f")],
                )
            )
            st.altair_chart(chart, use_container_width=True)
        except Exception:
            st.bar_chart(agg.set_index(kol)["belopp"])
        st.dataframe(agg.rename(columns={kol: h_grupp, "belopp": "Belopp (kr)"}), use_container_width=True, hide_index=True)
    else:
        st.write("Ingen data för vald period.")

with tab_likvider:
    likvider_data = las_likvider()
    fakturor_data = las_fakturor()

    (lik_ar,) = period_rad(
        "lik",
        [1],
        ["År"],
        [ar_lista],
        [ar_lista.index(idag.year)],
        ["lik_ar"],
    )

    ar_key = str(lik_ar)
    ar_info = likvider_data.get(ar_key, {"ingaende": 0.0, "manader": {}})
    manader_data = ar_info.get("manader", {})

    ingaende = st.number_input(
        f"Ingående belopp ({lik_ar}) kr",
        step=100.0,
        value=float(ar_info.get("ingaende", 0.0)),
        key=f"lik_ing_{lik_ar}",
    )

    rader = []
    lopande = float(ingaende)
    for m_idx, m_namn in enumerate(MANADER, start=1):
        m_sparad = manader_data.get(str(m_idx), {"torbjorn": 0.0, "eva": 0.0})
        t_val = float(m_sparad.get("torbjorn", 0.0))
        e_val = float(m_sparad.get("eva", 0.0))
        utg = sum(float(p.get("belopp", 0.0)) for p in fakturor_data if p["ar"] == lik_ar and p["manad"] == m_idx)
        lopande = lopande + t_val + e_val - utg
        rader.append({
            "Månad": m_namn,
            "Torbjörn": t_val,
            "Eva": e_val,
            "Utgifter": utg,
            "Saldo": lopande,
        })

    df_lik_in = pd.DataFrame(rader)

    st.caption("Redigera insättningar i tabellen nedan och klicka på Spara likvider.")
    df_lik = st.data_editor(
        df_lik_in[["Månad", "Torbjörn", "Eva", "Utgifter"]],
        use_container_width=True,
        hide_index=True,
        disabled=["Månad", "Utgifter"],
        column_config={
            "Månad": st.column_config.TextColumn("Månad"),
            "Torbjörn": st.column_config.NumberColumn("Torbjörn", format="%.2f kr", step=100.0),
            "Eva": st.column_config.NumberColumn("Eva", format="%.2f kr", step=100.0),
            "Utgifter": st.column_config.NumberColumn("Utgifter", format="%.2f kr"),
        },
        key=f"lik_tabell_{lik_ar}",
    )

    # Beräkna löpande saldo utifrån aktuella (ev. osparade) värden i tabellen
    saldo_rader = []
    lopande_vis = float(ingaende)
    for row in df_lik.to_dict("records"):
        t_v = float(row.get("Torbjörn", 0.0) or 0.0)
        e_v = float(row.get("Eva", 0.0) or 0.0)
        u_v = float(row.get("Utgifter", 0.0) or 0.0)
        lopande_vis = lopande_vis + t_v + e_v - u_v
        saldo_rader.append({
            "Månad": row["Månad"],
            "Saldo": lopande_vis,
        })

    df_saldo = pd.DataFrame(saldo_rader)
    styled_saldo = (
        df_saldo.style
        .set_properties(subset=["Saldo"], **{"background-color": "#e6f4ea", "font-weight": "bold"})
        .format({"Saldo": lambda x: f"{x:,.2f} kr".replace(",", " ")})
    )
    st.dataframe(styled_saldo, use_container_width=True, hide_index=True)

    if st.button("Spara likvider", key=f"save_lik_{lik_ar}", use_container_width=True):
        nya_manader = {}
        for m_idx, row in enumerate(df_lik.to_dict("records"), start=1):
            nya_manader[str(m_idx)] = {
                "torbjorn": float(row.get("Torbjörn", 0.0) or 0.0),
                "eva": float(row.get("Eva", 0.0) or 0.0),
            }
        likvider_data[ar_key] = {"ingaende": float(ingaende), "manader": nya_manader}
        spara_likvider(likvider_data)
        st.rerun()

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
