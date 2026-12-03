"""Flood Volume and Canal Capacity Checker - Streamlit entry point (navigation only)."""
import streamlit as st

from ui.components import DISCLAIMER, disclaimer
from ui.pages import about_page, input_page, results_page, steps_page

st.set_page_config(page_title="Flood Volume & Canal Capacity Checker", page_icon="🌊", layout="wide")

PAGES = {"1 · Input Data": input_page, "2 · Results": results_page,
         "3 · Step-by-Step": steps_page, "About & Assumptions": about_page}

with st.sidebar:
    st.title("🌊 Flood & Canal Checker")
    st.caption("Flood volume and drainage canal capacity")
    page = st.radio("Navigation", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption(DISCLAIMER)

PAGES[page]()
disclaimer()
