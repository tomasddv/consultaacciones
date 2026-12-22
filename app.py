from __future__ import annotations

from pathlib import Path

import streamlit as st
from verified_discounts import load_snapshot, render_client, render_coverage


BASE = Path(__file__).resolve().parent
DATA = BASE / "data"


st.set_page_config(page_title="Descuentos DDV", page_icon="%", layout="wide", initial_sidebar_state="collapsed")
st.markdown(
    """
    <style>
    :root { --ink:#17212b; --muted:#667085; --line:#d7dde5; --paper:#ffffff; --soft:#f4f7f9; --blue:#0866c6; --green:#087f5b; --amber:#9a6700; }
    .stApp { background:#f5f7f9; color:var(--ink); }
    .block-container { max-width:980px; padding-top:1rem; padding-bottom:3rem; }
    h1,h2,h3,p { letter-spacing:0 !important; }
    h1 { font-size:1.65rem !important; margin:0 0 .15rem 0 !important; }
    .eyebrow { color:var(--blue); font-weight:800; font-size:.75rem; text-transform:uppercase; margin-bottom:.2rem; }
    .subtle { color:var(--muted); font-size:.9rem; margin-bottom:1rem; }
    .client-head { background:var(--paper); border:1px solid var(--line); border-radius:6px; padding:1rem; margin:.75rem 0; }
    .client-name { font-size:1.22rem; font-weight:800; }
    .client-meta { color:var(--muted); font-size:.88rem; margin-top:.3rem; }
    .discount-card { background:var(--paper); border:1px solid var(--line); border-left:5px solid var(--blue); border-radius:6px; padding:.9rem 1rem; min-height:138px; margin:.35rem 0; }
    .family { font-size:.78rem; font-weight:800; color:var(--muted); text-transform:uppercase; }
    .pct { font-size:2.05rem; line-height:1.1; font-weight:850; margin:.28rem 0; }
    .threshold { color:var(--green); font-size:.92rem; font-weight:750; }
    .warning { color:var(--amber); font-size:.78rem; margin-top:.35rem; }
    div[data-testid="stTextInput"] input { min-height:48px; font-size:1rem; }
    div[data-testid="stButton"] button { min-height:46px; border-radius:6px; font-weight:750; }
    div[data-testid="stExpander"] { border-color:var(--line); border-radius:6px; background:var(--paper); }
    @media (max-width: 640px) {
      .block-container { padding: .75rem .75rem 2rem; }
      h1 { font-size:1.42rem !important; }
      .discount-card { min-height:0; }
      .pct { font-size:1.8rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Consulta de descuentos")
try:
    snapshot = load_snapshot(DATA / "verified_actions.json")
except (OSError, ValueError) as exc:
    st.error("No se encuentra un relevamiento válido de Chess.")
    st.stop()
st.caption(f"Chess ERP · Relevado el {snapshot['as_of']} · buscá por código o nombre de fantasía")
render_coverage(st,snapshot)
query = st.text_input("Cliente", placeholder="Ejemplo: 4020 o Gardelitos", label_visibility="collapsed")
render_client(st, snapshot, query)
with st.sidebar:
    st.subheader("Estado del relevamiento")
    st.metric("Acciones vigentes al relevamiento", len(snapshot["actions"]))
    if snapshot.get("scheduled_actions"): st.metric("Programadas al relevamiento", len(snapshot["scheduled_actions"]))
    st.metric("Grupos relevados", len(snapshot["members"]))
    st.caption("Las acciones vencidas se excluyen de la consulta.")
