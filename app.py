"""TP Copilot desk. English and German, switched from the top of the page."""

from __future__ import annotations

import html
from pathlib import Path

import pandas as pd
import streamlit as st

from tp_copilot.agents.critic_agent import critique_retrieval
from tp_copilot.agents.kg_agent import run_kg
from tp_copilot.agents.margin_agent import format_pct
from tp_copilot.agents.orchestrator import run_case
from tp_copilot.agents.rag_agent import answer_question
from tp_copilot.agents.screening_agent import evaluate, screen_text
from tp_copilot.eval.run_eval import run_eval
from tp_copilot.ingest.chunker import chunks_from_bytes
from tp_copilot.knowledge.graph import relation_label

st.set_page_config(
    page_title="Transfer Pricing Copilot",
    page_icon="§",
    layout="wide",
    initial_sidebar_state="expanded",
)

TEXT = {
    "de": {
        "kicker": "Portfolio · kein Mandat · keine Steuerberatung",
        "banner": "Funktion, Peers, Bandbreite, Zitat. Jede Zahl in dieser Akte ist prüfbar.",
        "side_title": "Fall",
        "year": "Prüfungsjahr",
        "reused_h": "Ablauf",
        "reused": "Funktion → Methode → Peers → Bandbreite → Akte.",
        "new_h": "Index",
        "new": "Studiennotizen zu OECD-Randnummern, § 1 AStG und der Matrix.",
        "missing_h": "Nicht enthalten",
        "missing": "Der OECD-Volltext. Eine eigene Datei bleibt nur in dieser Sitzung, Reiter Regelwerke.",
        "caption": "Härtetechnik AG ist erfunden. Die Vergleichsunternehmen auch.",
        "bookings": "Buchungen",
        "pl_metric": "HTPL Net Cost Plus",
        "us_metric": "HTUS Betriebsmarge",
        "high": "Befunde mit Gewicht",
        "tabs": ["Fallakte", "Regelwerke", "Screening", "Margentest", "Transaktionsmatrix", "Evaluation"],
        "chain": "Wertschöpfung",
        "pl_role": "Lohnfertiger",
        "de_role": "Prinzipal",
        "us_role": "Routinevertrieb",
        "pl_card": "Härtet nach Rezeptur. Energiepreis nur, wenn der Preis ihn nicht weitergibt.",
        "de_card": "Rezeptur, PPAP, 8D, OEM-Verträge. Restgewinn nach der Routinevergütung.",
        "us_card": "Kein Fertigungs-Know-how. Betriebsmarge, nicht der Markengewinn.",
        "arrows": "Lizenz HTPL → HTDE · Managementumlage HTUS → HTDE · Darlehen HTDE → HTPL",
        "findings": "Befunde",
        "critic": "Kritiker",
        "far": "Funktions- und Risikoanalyse",
        "functions": "Funktionen",
        "assets": "Wirtschaftsgüter",
        "risks": "Risiken",
        "ask_title": "Frage an die Regelwerke",
        "examples_label": "Beispielfragen",
        "examples": [
            "Warum TNMM statt Kostenaufschlag bei einem Lohnfertiger, wenn Energie und Gemeinkosten unterschiedlich zugeordnet werden?",
            "Wie funktioniert das Viertel der kleinsten Werte und der Median nach §1 Abs. 3a AStG?",
            "Wann entfällt das Transferpaket bei einer Funktionsverlagerung?",
            "Was steht in Randnummer 1.6 zum Fremdvergleichsgrundsatz?",
        ],
        "question": "Frage",
        "answer": "Antworten",
        "empty_q": "Bitte eine Frage eingeben.",
        "graph": "Wissensgraph",
        "upload": "Dokument hinzufügen",
        "upload_help": "PDF, TXT, MD oder XML mit Text. Bleibt in diesem Browser. Ein Foto ohne Textebene kann nicht zitiert werden.",
        "upload_empty": "In {name} steht kein lesbarer Text. Ein Foto oder ein bildbasierter Scan hat keine Absätze, die man zitieren kann.",
        "upload_big": "{name} ist größer als 8 MB. Bitte einen kürzeren Auszug verwenden.",
        "upload_ok": "{name}: {n} Abschnitte im Index dieser Sitzung.",
        "upload_clear": "Hochgeladene Dateien entfernen",
        "screen_title": "Vergleichbar mit dem polnischen Lohnfertiger?",
        "screen_lead": "Fünf-Falten-F1 **{f1}**. Die Tabelle ist out-of-fold, nicht die Trainingsmenge.",
        "description": "Unternehmensbeschreibung",
        "classify": "Einordnen",
        "empty_desc": "Bitte eine Beschreibung eingeben.",
        "yes": "vergleichbar",
        "no": "nicht vergleichbar",
        "prob": "Wahrscheinlichkeit",
        "for": "Wörter in Richtung vergleichbar",
        "against": "Wörter in Richtung nicht vergleichbar",
        "company": "Unternehmen",
        "label": "Label",
        "fold": "Out-of-fold",
        "sales": "Umsatz mit HTDE",
        "mfg": "Fertigungskosten",
        "op": "Operatives Ergebnis vor Lizenz",
        "indicator": "Kennzahl",
        "position": "Lage",
        "range": "Bandbreite",
        "median": "Median",
        "gap": "Median-Lücke",
        "oem_sales": "OEM-Umsatz",
        "op_us": "Operatives Ergebnis",
        "history": "Verlauf HTPL",
        "chart": "Balken in Prozent. 5,00 liegt in der Bandbreite. 2,00 im Jahr 2025 nicht.",
        "year_col": "Jahr",
        "energy_col": "Energie EUR",
        "matrix_help": "BMF-Merkblatt 2. April 2025, § 90 Abs. 3 AO. Darlehen: Volumen und Entgelt weichen ab. Managementumlage ohne Vertragsnamen.",
        "eval_title": "Zitiergenauigkeit",
        "q_col": "Frage",
        "hit_col": "Treffer",
        "exp_col": "Erwartet",
        "top_col": "Top 3",
        "yes_short": "ja",
        "no_short": "nein",
        "eval_note": "Getroffen heißt: eine akzeptierte Randnummer steht unter den drei besten Treffern. Die Fragen liegen im Repository.",
        "inside": "in der Bandbreite",
        "below": "unter der Bandbreite",
        "above": "über der Bandbreite",
        "method": "Methode",
        "steps": [
            ("01", "Charakterisieren", "Rezeptur und Kunde"),
            ("02", "Methode", "TNMM"),
            ("03", "Peers", "Gleiche Funktion"),
            ("04", "Bandbreite", "Quartil, Median"),
            ("05", "Akte", "Vertrag, Entgelt"),
            ("06", "Zitat", "Nur gefundene Rn."),
        ],
    },
    "en": {
        "kicker": "Portfolio · no engagement · not tax advice",
        "banner": "Function, peers, range, citation. Every figure in this file can be checked.",
        "side_title": "Case",
        "year": "Year under review",
        "reused_h": "Path",
        "reused": "Function → method → peers → range → file.",
        "new_h": "Index",
        "new": "Study notes on OECD paragraphs, § 1 AStG, and the matrix.",
        "missing_h": "Not included",
        "missing": "The OECD book. Your own file stays in this session, on Guidelines.",
        "caption": "Härtetechnik AG is fictional. So are the peer companies.",
        "bookings": "Bookings",
        "pl_metric": "HTPL net cost plus",
        "us_metric": "HTUS operating margin",
        "high": "Material findings",
        "tabs": ["Case file", "Guidelines", "Screening", "Margin test", "Transaction matrix", "Evaluation"],
        "chain": "Value chain",
        "pl_role": "Contract manufacturer",
        "de_role": "Principal",
        "us_role": "Limited-risk distributor",
        "pl_card": "Hardens to the recipe. Energy-price risk only if the price does not pass it on.",
        "de_card": "Recipe, PPAP, 8D, OEM contracts. Residual profit after routine returns.",
        "us_card": "No manufacturing know-how. An operating margin, not the brand profit.",
        "arrows": "Royalty HTPL → HTDE · Management charge HTUS → HTDE · Loan HTDE → HTPL",
        "findings": "Findings",
        "critic": "Critic",
        "far": "Functional analysis",
        "functions": "Functions",
        "assets": "Assets",
        "risks": "Risks",
        "ask_title": "Ask the guidelines",
        "examples_label": "Example questions",
        "examples": [
            "When should I use TNMM rather than the cost plus method for a contract manufacturer?",
            "What happens under German law if my margin is outside the interquartile range?",
            "Does the Polish plant have to value a transfer package if it only produces for the parent?",
            "What is the arm's length principle in Article 9?",
        ],
        "question": "Question",
        "answer": "Answer",
        "empty_q": "Enter a question first.",
        "graph": "Knowledge graph",
        "upload": "Add a document",
        "upload_help": "PDF, TXT, MD or XML with real text. Stays in this browser. A photo without a text layer cannot be cited.",
        "upload_empty": "{name} has no readable text. A photo or an image-only scan has no paragraphs to cite.",
        "upload_big": "{name} is larger than 8 MB. Use a shorter extract.",
        "upload_ok": "{name}: {n} sections in this session's index.",
        "upload_clear": "Remove uploaded files",
        "screen_title": "Comparable to the Polish contract manufacturer?",
        "screen_lead": "Five-fold F1 **{f1}**. The table is out-of-fold, not the training set.",
        "description": "Company description",
        "classify": "Classify",
        "empty_desc": "Enter a description first.",
        "yes": "comparable",
        "no": "not comparable",
        "prob": "Probability",
        "for": "Words pulling toward a match",
        "against": "Words pulling away",
        "company": "Company",
        "label": "Label",
        "fold": "Out-of-fold",
        "sales": "Sales to HTDE",
        "mfg": "Manufacturing costs",
        "op": "Operating profit before royalty",
        "indicator": "Indicator",
        "position": "Position",
        "range": "Range",
        "median": "Median",
        "gap": "Gap to the median",
        "oem_sales": "OEM sales",
        "op_us": "Operating profit",
        "history": "HTPL over time",
        "chart": "Bars are percent. 5.00 is inside the range. 2.00 in 2025 is not.",
        "year_col": "Year",
        "energy_col": "Energy EUR",
        "matrix_help": "BMF leaflet of 2 April 2025, § 90 (3) AO. Loan: volume and consideration differ. Management charge has no contract name.",
        "eval_title": "Citation accuracy",
        "q_col": "Question",
        "hit_col": "Hit",
        "exp_col": "Expected",
        "top_col": "Top 3",
        "yes_short": "yes",
        "no_short": "no",
        "eval_note": "A hit means an accepted paragraph is among the top 3. The questions are in the repository.",
        "inside": "inside the range",
        "below": "below the range",
        "above": "above the range",
        "method": "Method",
        "steps": [
            ("01", "Characterize", "Recipe and customer"),
            ("02", "Method", "TNMM"),
            ("03", "Peers", "Same function"),
            ("04", "Range", "Quartile, median"),
            ("05", "File", "Contract, price"),
            ("06", "Citation", "Retrieved only"),
        ],
    },
}

SEVERITY = {"high": "warn", "medium": "mid", "ok": "ok"}
MAX_UPLOAD = 8_000_000


def tr(lang: str, key: str) -> str:
    return TEXT[lang][key]


def money(value: int, lang: str) -> str:
    grouped = f"{abs(int(value)):,.0f}"
    if lang == "de":
        return grouped.replace(",", ".") + " €"
    return "€" + grouped


def pct(value: float, lang: str) -> str:
    text = format_pct(value)
    if lang == "de":
        text = text.replace(".", ",")
    return text


def party(code: str, place: str, role: str, body: str) -> str:
    return (
        f"<article class='party'><span>{html.escape(code)}</span>"
        f"<b>{html.escape(place)}</b><em>{html.escape(role)}</em>"
        f"<p>{html.escape(body)}</p></article>"
    )


def workpaper(title: str, rows: list[tuple[str, str]], kind: str = "") -> str:
    lines = "".join(
        f"<div class='line'><span>{html.escape(label)}</span><span>{html.escape(value)}</span></div>"
        for label, value in rows
    )
    klass = f"card sheet {kind}".strip()
    return f"<div class='{klass}'><strong>{html.escape(title)}</strong>{lines}</div>"


@st.cache_data(show_spinner=False)
def cached_case(year: int) -> dict:
    case = run_case(year)
    case["matrix"] = case["matrix"].to_dict(orient="records")
    return case


@st.cache_data(show_spinner=False)
def cached_eval() -> dict:
    return run_eval()


@st.cache_data(show_spinner=False)
def cached_screen() -> dict:
    return evaluate()


def _suffix(name: str) -> str:
    return Path(name).suffix.lower()


def index_uploads(files) -> list[dict]:
    """Parse the current picker contents. Earlier files drop out when removed."""
    cache = st.session_state.setdefault("upload_cache", {})
    chunks: list[dict] = []
    notes: list[tuple[str, str]] = []
    for file in files or []:
        if _suffix(file.name) not in {".pdf", ".txt", ".md", ".xml"}:
            notes.append(("empty", file.name))
            continue
        if file.size > MAX_UPLOAD:
            notes.append(("big", file.name))
            continue
        signature = (file.name, file.size)
        if signature not in cache:
            cache[signature] = chunks_from_bytes(file.name, file.getvalue())
        parsed = cache[signature]
        if not parsed:
            notes.append(("empty", file.name))
            continue
        chunks.extend(parsed)
        notes.append(("ok", f"{file.name}|{len(parsed)}"))
    st.session_state["upload_chunks"] = chunks
    return notes


st.markdown(
    """
    <style>
    header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stDecoration"] {display: none;}
    .stApp {background: #f4f6f8; color: #1a1d21; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;}
    .block-container {padding-top: 0.85rem; padding-bottom: 2rem; max-width: 1120px;}
    h1, h2, h3 {letter-spacing: -0.03em; font-weight: 600;}
    h2, h3 {font-size: 1.05rem; margin-top: 0.2rem;}
    section[data-testid="stSidebar"] {background: #fff; border-right: 1px solid #e3e6ea;}
    section[data-testid="stSidebar"] [data-testid="stMarkdown"] p {font-size: 0.9rem; line-height: 1.4;}
    .mast {
        background: #fff; border: 1px solid #e3e6ea; border-top: 3px solid #0b3a5b;
        padding: 0.85rem 1rem 0.8rem; margin: 0.15rem 0 0.7rem;
    }
    .mast h1 {margin: 0.15rem 0 0.2rem; font-size: 1.65rem; color: #1a1d21;}
    .mast p {margin: 0; color: #3d4654; font-size: 0.98rem;}
    .kicker {color: #5c6770; font-size: 0.68rem; letter-spacing: 0.14em; text-transform: uppercase;}
    .rail {display: grid; grid-template-columns: repeat(6, 1fr); gap: 0.4rem; margin: 0 0 0.7rem;}
    .step {background: #fff; border: 1px solid #e3e6ea; padding: 0.45rem 0.55rem 0.5rem;}
    .step b {display: block; color: #0b3a5b; font-size: 0.68rem; letter-spacing: 0.08em;}
    .step span {display: block; margin-top: 0.12rem; font-size: 0.86rem; color: #1a1d21;}
    .chain {display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.5rem; margin: 0.2rem 0 0.35rem;}
    .party {background: #fff; border: 1px solid #e3e6ea; padding: 0.7rem 0.8rem 0.75rem;}
    .party span {color: #0b3a5b; font-size: 0.72rem; letter-spacing: 0.12em; font-weight: 650;}
    .party b {display: block; font-size: 1.02rem; margin: 0.1rem 0;}
    .party em {display: block; color: #5c6770; font-style: normal; font-size: 0.78rem; margin-bottom: 0.35rem;}
    .party p {margin: 0; font-size: 0.9rem; line-height: 1.35;}
    .sheet {background: #fff; border: 1px solid #e3e6ea; border-left: 3px solid #0b3a5b; padding: 0.65rem 0.85rem 0.4rem; margin: 0 0 0.45rem;}
    .sheet strong {display: block; margin-bottom: 0.25rem; font-size: 0.95rem;}
    .sheet .line {display: grid; grid-template-columns: 12.5rem 1fr; gap: 0.15rem 0.8rem; padding: 0.28rem 0; border-top: 1px solid #eef1f4; font-size: 0.9rem;}
    .sheet .line span:first-child {color: #5c6770;}
    .warn {border-left-color: #8a3b12;}
    .ok {border-left-color: #1f6b4a;}
    .mid {border-left-color: #8a6a12;}
    .critic {margin: 0.1rem 0 0.4rem; padding: 0;}
    .critic li {list-style: none; background: #fff; border: 1px solid #e3e6ea; border-left: 3px solid #0b3a5b; padding: 0.45rem 0.7rem; margin: 0 0 0.35rem; font-size: 0.9rem; line-height: 1.4;}
    div[data-testid="stMetric"] {background: #fff; border: 1px solid #e3e6ea; border-top: 3px solid #0b3a5b; padding: 0.55rem 0.75rem 0.35rem;}
    div[data-testid="stMetricLabel"] {font-size: 0.75rem; color: #5c6770;}
    div[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums; letter-spacing: -0.03em;}
    div[data-testid="stMetricDelta"] {color: #3d4654;}
    .stTabs [data-baseweb="tab-list"] {gap: 0.15rem; border-bottom: 1px solid #e3e6ea;}
    .stTabs [data-baseweb="tab"] {font-size: 0.86rem; padding: 0.4rem 0.7rem;}
    @media (max-width: 800px) {
      .rail, .chain {grid-template-columns: 1fr 1fr;}
      .sheet .line {grid-template-columns: 1fr;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)

switch_left, switch_right = st.columns([4.4, 1.7])
with switch_left:
    st.markdown(
        "<div class='kicker' style='padding-top:0.55rem'>Sprache · Language</div>",
        unsafe_allow_html=True,
    )
with switch_right:
    lang = st.segmented_control(
        "Sprache · Language",
        options=["de", "en"],
        default="de",
        format_func=lambda code: "Deutsch" if code == "de" else "English",
        label_visibility="collapsed",
        key="lang",
    )
if lang not in ("de", "en"):
    lang = "de"
S = TEXT[lang]

st.markdown(
    f"""
    <div class="mast">
      <div class="kicker">{html.escape(S['kicker'])}</div>
      <h1>Transfer Pricing Copilot</h1>
      <p>{html.escape(S['banner'])}</p>
    </div>
    """,
    unsafe_allow_html=True,
)
steps_html = "".join(
    f"<div class='step'><b>{html.escape(number)}</b><span>{html.escape(title)}</span>{html.escape(body)}</div>"
    for number, title, body in S["steps"]
)
st.markdown(f"<div class='rail'>{steps_html}</div>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown(f"<div class='kicker'>{html.escape(S['side_title'])}</div>", unsafe_allow_html=True)
    year = st.selectbox(S["year"], [2025, 2024, 2023], index=0, key="review_year")
    st.markdown(f"**{S['reused_h']}**\n\n{S['reused']}")
    st.markdown(f"**{S['new_h']}**\n\n{S['new']}")
    st.markdown(f"**{S['missing_h']}**\n\n{S['missing']}")
    st.caption(S["caption"])

case = cached_case(year)
assessment = case["assessment"]
high = sum(1 for item in case["findings"] if item["severity"] == "high")
lage = {"inside": S["inside"], "below": S["below"], "above": S["above"]}

metric_cols = st.columns(4)
metric_cols[0].metric(S["bookings"], f"{case['ledger_rows']}")
metric_cols[1].metric(
    S["pl_metric"],
    pct(assessment["htpl"]["net_cost_plus"], lang),
    delta=lage[assessment["htpl_position"]],
    delta_color="off",
)
metric_cols[2].metric(
    S["us_metric"],
    pct(assessment["htus"]["operating_margin"], lang),
    delta=lage[assessment["htus_position"]],
    delta_color="off",
)
metric_cols[3].metric(S["high"], high)

tabs = st.tabs(S["tabs"])
tab_case, tab_rag, tab_screen, tab_margin, tab_matrix, tab_eval = tabs

with tab_case:
    st.subheader(S["chain"])
    place_pl = "Polen" if lang == "de" else "Poland"
    chain = (
        party("HTPL", place_pl, S["pl_role"], S["pl_card"])
        + party("HTDE", "Stuttgart", S["de_role"], S["de_card"])
        + party("HTUS", "Detroit", S["us_role"], S["us_card"])
    )
    st.markdown(f"<div class='chain'>{chain}</div>", unsafe_allow_html=True)
    st.caption(S["arrows"])
    if lang == "en":
        st.caption(case["far"]["case_en"])
    else:
        st.caption(case["far"]["case"])

    st.subheader(f"{S['findings']} {year}")
    for finding in case["findings"]:
        title = finding["title_en"] if lang == "en" else finding["title"]
        rows = finding["rows_en"] if lang == "en" else finding["rows"]
        st.markdown(workpaper(title, rows, SEVERITY.get(finding["severity"], "mid")), unsafe_allow_html=True)
        st.write("")

    st.subheader(S["critic"])
    critic_notes = case["critic"]["notes_en"] if lang == "en" else case["critic"]["notes"]
    items = "".join(f"<li>{html.escape(note)}</li>" for note in critic_notes)
    st.markdown(f"<ul class='critic'>{items}</ul>", unsafe_allow_html=True)

    with st.expander(S["far"]):
        for profile in case["far"]["profiles"]:
            suffix = "_en" if lang == "en" else ""
            characterization = profile.get(f"characterization{suffix}", profile["characterization"])
            why = profile.get(f"why{suffix}", profile["why"])
            method = profile.get(f"method{suffix}", profile["method"])
            st.markdown(f"**{profile['name']} — {characterization}**")
            st.write(why)
            st.caption(f"{S['method']}: {method}")
            cols = st.columns(3)
            cols[0].write(S["functions"])
            cols[0].write(profile.get(f"functions{suffix}", profile["functions"]))
            cols[1].write(S["assets"])
            cols[1].write(profile.get(f"assets{suffix}", profile["assets"]))
            cols[2].write(S["risks"])
            cols[2].write(profile.get(f"risks{suffix}", profile["risks"]))

with tab_rag:
    st.subheader(S["ask_title"])
    if "upload_key" not in st.session_state:
        st.session_state.upload_key = 0
    uploads = st.file_uploader(
        S["upload"],
        type=["pdf", "txt", "md", "xml"],
        accept_multiple_files=True,
        help=S["upload_help"],
        key=f"uploads-{st.session_state.upload_key}",
    )
    for kind, payload in index_uploads(uploads):
        if kind == "ok":
            name, count = payload.split("|", 1)
            st.caption(S["upload_ok"].format(name=name, n=count))
        elif kind == "big":
            st.warning(S["upload_big"].format(name=payload))
        else:
            st.warning(S["upload_empty"].format(name=payload))
    if st.session_state.get("upload_chunks") and st.button(S["upload_clear"]):
        st.session_state.upload_key += 1
        st.session_state["upload_chunks"] = []
        st.session_state.pop("asked_q", None)
        st.rerun()

    example = st.selectbox(S["examples_label"], S["examples"], key=f"ex-{lang}")
    qkey = f"q-{lang}"
    if st.session_state.get(f"seen-{lang}") != example:
        st.session_state[f"seen-{lang}"] = example
        st.session_state[qkey] = example
    question = st.text_area(S["question"], key=qkey, height=90)

    extra = st.session_state.get("upload_chunks") or None
    should_answer = st.button(S["answer"], type="primary")
    same_question = st.session_state.get("asked_q") == question and bool(question.strip())
    language_changed = same_question and st.session_state.get("asked_lang") != lang
    if should_answer or language_changed:
        if not question.strip():
            st.warning(S["empty_q"])
        else:
            rag = answer_question(question, lang=lang, extra_chunks=extra)
            graph = run_kg(question)
            critic = critique_retrieval(rag["citations"], rag["hits"])
            st.session_state["asked_q"] = question
            st.session_state["asked_lang"] = lang
            st.session_state["asked_view"] = {"rag": rag, "graph": graph, "critic": critic}
    view = st.session_state.get("asked_view") if st.session_state.get("asked_lang") == lang else None
    if view and st.session_state.get("asked_q") == question:
        st.markdown(view["rag"]["answer"])
        edges = view["graph"]["edges"] if view["graph"] else []
        if edges:
            st.markdown(f"**{S['graph']}**")
            for edge in edges:
                note = edge["note_de"] if lang == "de" else edge["note_en"]
                label = relation_label(edge["relation"], lang)
                st.write(f"{edge['src']} — {label} → {edge['dst']}. {note}")
        if view["critic"]:
            critic_line = view["critic"]["notes_en"] if lang == "en" else view["critic"]["notes"]
            st.caption(S["critic"] + ": " + " ".join(critic_line))

with tab_screen:
    st.subheader(S["screen_title"])
    screen_report = cached_screen()
    st.markdown(S["screen_lead"].format(f1=f"{screen_report['f1_mean']:.0%}"))
    description = st.text_area(
        S["description"],
        value="Contract manufacturer of induction-hardened steel shafts. The customer owns the recipe and the OEM contract. The plant has no brand of its own.",
        height=90,
        key="screen-text",
    )
    if st.button(S["classify"]):
        if not description.strip():
            st.warning(S["empty_desc"])
        else:
            st.session_state["screen_decision"] = screen_text(description)
            st.session_state["screen_for"] = description
    decision = st.session_state.get("screen_decision")
    if decision and st.session_state.get("screen_for") == description:
        label = S["yes"] if decision["comparable"] else S["no"]
        st.write(f"**{label}** · {S['prob']} {decision['probability']:.0%}")
        st.write(S["for"] + ": " + ", ".join(decision["reasons_for"]))
        st.write(S["against"] + ": " + ", ".join(decision["reasons_against"]))
    rows = [
        {
            S["company"]: row["name"],
            S["label"]: S["yes"] if row["label"] else S["no"],
            S["fold"]: S["yes"] if row["prediction"] else S["no"],
            "Net Cost Plus": pct(row["net_cost_plus"], lang) if row["net_cost_plus"] else "—",
        }
        for row in screen_report["rows"]
    ]
    st.dataframe(rows, hide_index=True, width="stretch")

with tab_margin:
    st.subheader(f"TNMM {year}")
    htpl_rows = [
        (S["sales"], money(assessment["htpl"]["revenue"], lang)),
        (S["mfg"], money(assessment["htpl"]["manufacturing_costs"], lang)),
        (S["op"], money(assessment["htpl"]["operating_profit_before_royalty"], lang)),
        (S["indicator"], pct(assessment["htpl"]["net_cost_plus"], lang)),
        (S["position"], lage[assessment["htpl_position"]]),
        (S["range"], f"{pct(assessment['cm_range']['low'], lang)} – {pct(assessment['cm_range']['high'], lang)}"),
        (S["median"], pct(assessment["cm_range"]["median"], lang)),
    ]
    if assessment["htpl_adjustment"]:
        htpl_rows.append((S["gap"], money(assessment["htpl_adjustment"]["profit_eur"], lang)))
    htus_rows = [
        (S["oem_sales"], money(assessment["htus"]["revenue"], lang)),
        (S["op_us"], money(assessment["htus"]["operating_profit"], lang)),
        (S["indicator"], pct(assessment["htus"]["operating_margin"], lang)),
        (S["position"], lage[assessment["htus_position"]]),
        (S["range"], f"{pct(assessment['lrd_range']['low'], lang)} – {pct(assessment['lrd_range']['high'], lang)}"),
        (S["median"], pct(assessment["lrd_range"]["median"], lang)),
    ]
    if assessment["htus"]["berry_ratio"] is not None:
        berry = f"{assessment['htus']['berry_ratio']:.2f}"
        if lang == "de":
            berry = berry.replace(".", ",")
        htus_rows.append(("Berry Ratio", berry))
    us_name = "Betriebsmarge" if lang == "de" else "Operating margin"
    left, right = st.columns(2)
    with left:
        st.markdown(workpaper("HTPL · Net Cost Plus", htpl_rows, SEVERITY.get("high" if assessment["htpl_position"] != "inside" else "ok", "ok")), unsafe_allow_html=True)
    with right:
        st.markdown(workpaper(f"HTUS · {us_name}", htus_rows, SEVERITY.get("high" if assessment["htus_position"] != "inside" else "ok", "ok")), unsafe_allow_html=True)

    st.markdown(f"**{S['history']}**")
    history = [
        {
            S["year_col"]: item["year"],
            "Net Cost Plus": round(item["net_cost_plus"] * 100, 2),
            S["energy_col"]: item["energy"],
        }
        for item in assessment["history"]["HTPL"]
    ]
    st.bar_chart(pd.DataFrame(history).set_index(S["year_col"])[["Net Cost Plus"]], height=220)
    st.caption(S["chart"])
    st.dataframe(history, hide_index=True, width="stretch")

with tab_matrix:
    st.subheader(f"{S['tabs'][4]} {year}")
    st.caption(S["matrix_help"])
    if lang == "en":
        matrix_rows = [
            {
                "Subject": row["gegenstand_en"],
                "Type": row["art_en"],
                "Provider": row["leistungserbringer"],
                "Recipient": row["leistungsempfaenger"],
                "Volume EUR": row["volumen_eur"],
                "Consideration EUR": row["entgelt_eur"],
                "Contract": row["vertrag"] or "—",
                "Method": row["methode_en"],
                "Territories": row["steuerhoheitsgebiete_en"],
                "Outside ordinary taxation": row["ausserhalb_regelbesteuerung_en"],
            }
            for row in case["matrix"]
        ]
    else:
        matrix_rows = [
            {
                "Gegenstand": row["gegenstand"],
                "Art": row["art"],
                "Leistungserbringer": row["leistungserbringer"],
                "Leistungsempfänger": row["leistungsempfaenger"],
                "Volumen EUR": row["volumen_eur"],
                "Entgelt EUR": row["entgelt_eur"],
                "Vertrag": row["vertrag"] or "—",
                "Methode": row["methode"],
                "Steuerhoheitsgebiete": row["steuerhoheitsgebiete"],
                "Außerhalb Regelbesteuerung": row["ausserhalb_regelbesteuerung"],
            }
            for row in case["matrix"]
        ]
    st.dataframe(matrix_rows, hide_index=True, width="stretch")

with tab_eval:
    st.subheader(S["eval_title"])
    report = cached_eval()
    st.metric("Top-3", f"{report['hits']} / {report['total']} · {report['accuracy']:.0%}")
    st.dataframe(
        [
            {
                S["q_col"]: row["question"],
                S["hit_col"]: S["yes_short"] if row["ok"] else S["no_short"],
                S["exp_col"]: ", ".join(row["accept"]),
                S["top_col"]: ", ".join(row["got"]),
            }
            for row in report["rows"]
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption(S["eval_note"])
