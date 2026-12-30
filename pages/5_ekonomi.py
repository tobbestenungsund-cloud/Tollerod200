import io
import json
import re
from datetime import date
from pathlib import Path
import pandas as pd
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

    [class*="st-key-period_box_"] {
        background-color: #e6f4ea !important;
        border: 1.5px solid #6fbf73 !important;
        border-radius: 8px !important;
        padding: 6px 12px 4px 12px !important;
        margin-bottom: 10px !important;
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


def justera_belopp1_fran_belopp2(total_key: str, bel1_key: str, bel2_key: str):
    total = float(st.session_state.get(total_key, 0.0) or 0.0)
    bel2 = float(st.session_state.get(bel2_key, 0.0) or 0.0)
    st.session_state[bel1_key] = round(max(0.0, total - bel2), 2)


def justera_belopp1_fran_total(total_key: str, split_key: str, bel1_key: str, bel2_key: str):
    total = float(st.session_state.get(total_key, 0.0) or 0.0)
    if st.session_state.get(split_key, False):
        bel2 = float(st.session_state.get(bel2_key, 0.0) or 0.0)
        st.session_state[bel1_key] = round(max(0.0, total - bel2), 2)
    else:
        st.session_state[bel1_key] = round(total, 2)


def period_rad(box_key, cols_spec, labels, options_list, indices, keys):
    try:
        box = st.container(border=True, key=f"period_box_{box_key}")
    except TypeError:
        box = st.container(border=True)
    with box:
        cols = st.columns(cols_spec)
        vals = []
        for col, lbl, opts, idx, key in zip(cols, labels, options_list, indices, keys):
            with col:
                vals.append(st.selectbox(lbl, opts, index=idx, key=key))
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
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def spara_fakturor(poster):
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(poster, ensure_ascii=False, indent=2), encoding="utf-8")


def normalisera_fordelning(post):
    ford = post.get("fordelning")
    if isinstance(ford, list) and ford:
        ren = []
        for rad in ford:
            konto = str(rad.get("konto") or post.get("konto") or "Gemensamt konto").strip()
            del_text = str(rad.get("del") or "").strip()
            bel = float(rad.get("belopp", 0.0) or 0.0)
            ren.append({"konto": konto, "del": del_text, "belopp": bel})
        return ren
    return [{
        "konto": str(post.get("konto") or "Gemensamt konto"),
        "del": "",
        "belopp": float(post.get("belopp", 0.0) or 0.0),
    }]


def konto_sammanfattning(post):
    ford = normalisera_fordelning(post)
    if len(ford) <= 1:
        return ford[0]["konto"]
    delar = []
    for rad in ford:
        etikett = f"{rad['konto']} ({rad['del']})" if rad.get("del") else rad["konto"]
        delar.append(f"{etikett}: {rad['belopp']:,.2f}".replace(",", " "))
    return " | ".join(delar)


def rader_for_diagram(poster, ar_val, konto_filter=None, manad_val=None):
    rader = []
    for p in poster:
        if p.get("ar") != ar_val:
            continue
        if manad_val is not None and p.get("manad") != manad_val:
            continue
        ford = normalisera_fordelning(p)
        for rad in ford:
            if konto_filter and konto_filter != "Alla konton" and rad["konto"] != konto_filter:
                continue
            rader.append({
                "manad": p.get("manad"),
                "avs": p.get("avs", "Okänd"),
                "konto": rad["konto"],
                "belopp": float(rad["belopp"]),
            })
    return rader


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
        ford = normalisera_fordelning(p)

        st.markdown(f"<div class='{klass}'>", unsafe_allow_html=True)
        col_a, col_b, col_c, col_d, col_e, col_f, col_g, col_h = st.columns([2.4, 1.0, 1.0, 1.0, 1.8, 0.75, 0.65, 0.75])
        col_a.write(f"**{p['avs']}** — {p['filnamn']}")
        col_b.write(f"{p['forfallodatum']}")
        col_c.write(f"**{float(p.get('belopp', 0.0)):,.2f} kr**".replace(",", " "))
        col_d.write(f"BG: {p.get('bankgiro') or '-'}")
        col_e.write(konto_sammanfattning(p))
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
            e_bel_key = f"e_bel_{nyckel}"
            e_bel1_key = f"e_bel1_{nyckel}"
            e_bel2_key = f"e_bel2_{nyckel}"
            e_has2_key = f"e_has2_{nyckel}"

            f1_del = ford[0].get("del", "") if ford else ""
            f1_bel = float(ford[0].get("belopp", p.get("belopp", 0.0))) if ford else float(p.get("belopp", 0.0))
            f2 = ford[1] if len(ford) > 1 else {"konto": konton[0], "del": "Bredband", "belopp": 0.0}

            init_marker = f"e_init_{nyckel}_{real_idx}"
            if not st.session_state.get(init_marker):
                st.session_state[e_bel_key] = float(p.get("belopp", 0.0))
                st.session_state[e_bel1_key] = f1_bel
                st.session_state[e_bel2_key] = float(f2.get("belopp", 0.0))
                st.session_state[e_has2_key] = len(ford) > 1
                st.session_state[init_marker] = True

            ny_bel = e5.number_input(
                "Slutsumma",
                min_value=0.0,
                step=0.01,
                key=e_bel_key,
                on_change=justera_belopp1_fran_total,
                args=(e_bel_key, e_has2_key, e_bel1_key, e_bel2_key),
            )
            konto_val = ford[0]["konto"] if ford else konton[0]
            konto_options = konton if konto_val in konton else [konto_val] + konton
            ny_kon = e6.selectbox("Konto 1", konto_options, index=konto_options.index(konto_val), key=f"e_kon_{nyckel}")
            ny_bg = e7.text_input("BG", value=p.get("bankgiro", ""), key=f"e_bg_{nyckel}")
            ny_ocr = e8.text_input("OCR", value=p.get("ocr", ""), key=f"e_ocr_{nyckel}")

            d1, d2, d3, d4, d5, d6 = st.columns([1.2, 1.0, 1.2, 1.2, 1.0, 1.2])
            ny_del1 = d1.text_input("Del 1", value=f1_del, key=f"e_del1_{nyckel}")
            ny_bel1 = d2.number_input("Belopp 1", min_value=0.0, step=0.01, key=e_bel1_key)
            har_del2 = d3.checkbox(
                "Fördela på konto 2",
                key=e_has2_key,
                on_change=justera_belopp1_fran_total,
                args=(e_bel_key, e_has2_key, e_bel1_key, e_bel2_key),
            )
            if har_del2:
                k2_val = f2.get("konto", konton[0])
                k2_opts = konton if k2_val in konton else [k2_val] + konton
                ny_kon2 = d4.selectbox("Konto 2", k2_opts, index=k2_opts.index(k2_val), key=f"e_kon2_{nyckel}")
                ny_del2 = d5.text_input("Del 2", value=f2.get("del", ""), key=f"e_del2_{nyckel}")
                ny_bel2 = d6.number_input(
                    "Belopp 2",
                    min_value=0.0,
                    step=0.01,
                    key=e_bel2_key,
                    on_change=justera_belopp1_fran_belopp2,
                    args=(e_bel_key, e_bel1_key, e_bel2_key),
                )
            else:
                ny_kon2, ny_del2, ny_bel2 = ny_kon, "", 0.0

            s1, s2 = st.columns([1, 1])
            if s1.button("Spara ändring", key=f"save_edit_{nyckel}", use_container_width=True):
                ny_ford = [{"konto": ny_kon, "del": ny_del1.strip(), "belopp": float(ny_bel1)}]
                if har_del2 and float(ny_bel2) > 0:
                    ny_ford.append({"konto": ny_kon2, "del": ny_del2.strip(), "belopp": float(ny_bel2)})
                poster[real_idx].update({
                    "avs": ny_avs.strip() or "Okänd",
                    "ar": ny_ar,
                    "manad": MANADER.index(ny_man) + 1,
                    "forfallodatum": ny_dat.isoformat(),
                    "belopp": float(ny_bel),
                    "konto": ny_kon,
                    "fordelning": ny_ford,
                    "bankgiro": ny_bg.strip(),
                    "ocr": ny_ocr.strip(),
                })
                spara_fakturor(poster)
                st.session_state.pop(init_marker, None)
                st.session_state.redigera_nyckel = None
                st.rerun()
            if s2.button("Avbryt", key=f"cancel_edit_{nyckel}", use_container_width=True):
                st.session_state.pop(init_marker, None)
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

            bel_key = f"bel_{f.name}_{i}"
            split_key = f"split_{f.name}_{i}"
            bel1_key = f"bel1_{f.name}_{i}"
            bel2_key = f"bel2_{f.name}_{i}"
            init_key = f"init_{f.name}_{i}"

            if not st.session_state.get(init_key):
                st.session_state[bel_key] = float(belopp_auto)
                st.session_state[bel1_key] = float(belopp_auto)
                st.session_state[bel2_key] = 0.0
                st.session_state[init_key] = True

            c1, c2, c3, c4, c5, c6, c7 = st.columns([1.8, 1.1, 1.0, 1.3, 1.0, 1.2, 0.8])
            with c1:
                avs = st.text_input("Avsändare", value=avs_auto, key=f"avs_{f.name}_{i}")
            with c2:
                forfall = st.date_input("Förfallodatum", value=datum_auto, key=f"dat_{f.name}_{i}")
            with c3:
                slutsumma = st.number_input(
                    "Slutsumma (kr)",
                    min_value=0.0,
                    step=0.01,
                    key=bel_key,
                    on_change=justera_belopp1_fran_total,
                    args=(bel_key, split_key, bel1_key, bel2_key),
                )
            with c4:
                konto_idx = KONTON.index(konto_auto) if konto_auto in KONTON else 0
                konto1 = st.selectbox("Konto 1", KONTON, index=konto_idx, key=f"kon_{f.name}_{i}")
            with c5:
                bankgiro = st.text_input("Bankgiro", value=bg_auto, key=f"bg_{f.name}_{i}")
            with c6:
                ocr = st.text_input("OCR", value=ocr_auto, key=f"ocr_{f.name}_{i}")
            with c7:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                spara_klick = st.button("Spara", key=f"save_{f.name}_{i}", use_container_width=True)

            dela_upp = st.checkbox(
                "Fördela slutsumman på flera konton (samma faktura)",
                key=split_key,
                on_change=justera_belopp1_fran_total,
                args=(bel_key, split_key, bel1_key, bel2_key),
            )
            del1_text, belopp1, konto2, del2_text, belopp2 = "Elnät", float(slutsumma), KONTON[0], "Bredband", 0.0
            if dela_upp:
                s1, s2, s3, s4, s5 = st.columns([1.2, 1.0, 1.3, 1.2, 1.0])
                with s1:
                    del1_text = st.text_input("Post 1", value="Elnät", key=f"del1_{f.name}_{i}")
                with s2:
                    belopp1 = st.number_input("Belopp 1 (kr)", min_value=0.0, step=0.01, key=bel1_key)
                with s3:
                    k2_idx = (konto_idx + 1) % len(KONTON) if len(KONTON) > 1 else 0
                    konto2 = st.selectbox("Konto 2", KONTON, index=k2_idx, key=f"kon2_{f.name}_{i}")
                with s4:
                    del2_text = st.text_input("Post 2", value="Bredband", key=f"del2_{f.name}_{i}")
                with s5:
                    belopp2 = st.number_input(
                        "Belopp 2 (kr)",
                        min_value=0.0,
                        step=0.01,
                        key=bel2_key,
                        on_change=justera_belopp1_fran_belopp2,
                        args=(bel_key, bel1_key, bel2_key),
                    )

            if spara_klick:
                poster = las_fakturor()
                fordelning = [{"konto": konto1, "del": del1_text.strip(), "belopp": float(belopp1 if dela_upp else slutsumma)}]
                if dela_upp and float(belopp2) > 0:
                    fordelning.append({"konto": konto2, "del": del2_text.strip(), "belopp": float(belopp2)})
                poster.append({
                    "filnamn": f"{forfall.isoformat()}_{f.name}",
                    "avs": avs.strip() or "Okänd",
                    "forfallodatum": forfall.isoformat(),
                    "ar": in_ar,
                    "manad": in_manad,
                    "belopp": float(slutsumma),
                    "konto": konto1,
                    "fordelning": fordelning,
                    "bankgiro": bankgiro.strip(),
                    "ocr": ocr.strip(),
                    "betald": False,
                })
                spara_fakturor(poster)
                st.session_state.pop(init_key, None)
                st.toast(f"Sparad i {in_manad_namn} {in_ar}")
                st.rerun()

    m1, m2, m3, m4, m5, m6, m7 = st.columns([1.8, 1.1, 1.0, 1.3, 1.0, 1.2, 0.8])
    with m1:
        man_avs = st.text_input("Avsändare", key="man_avs")
    with m2:
        man_forfall = st.date_input("Förfallodatum", value=idag, key="man_dat")
    with m3:
        man_belopp = st.number_input("Slutsumma (kr)", min_value=0.0, step=0.01, value=0.0, key="man_bel")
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
                "fordelning": [{"konto": man_konto, "del": "", "belopp": float(man_belopp)}],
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

    filtrerade = rader_for_diagram(poster, diag_ar, konto_filter=diag_konto, manad_val=vald_m)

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

    m_nr = MANADER.index(h_man_val) + 1 if h_man_val != "Hela året" else None
    filtrerade = rader_for_diagram(poster, h_ar, konto_filter=None, manad_val=m_nr)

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

    df_lik = st.data_editor(
        pd.DataFrame(rader),
        use_container_width=True,
        hide_index=True,
        disabled=["Månad", "Utgifter", "Saldo"],
        column_config={
            "Månad": st.column_config.TextColumn("Månad"),
            "Torbjörn": st.column_config.NumberColumn("Torbjörn", format="%.2f kr", step=100.0),
            "Eva": st.column_config.NumberColumn("Eva", format="%.2f kr", step=100.0),
            "Utgifter": st.column_config.NumberColumn("Utgifter", format="%.2f kr"),
            "Saldo": st.column_config.NumberColumn("Saldo", format="%.2f kr"),
        },
        key=f"lik_tabell_{lik_ar}",
    )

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
