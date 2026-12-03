"""Reusable display pieces: disclaimer, status banner, message lists, number formatting."""
import streamlit as st

DISCLAIMER = ("**Disclaimer:** Educational tool developed for academic purposes. Results are estimates based on "
              "simplified assumptions (steady uniform flow, no channel storage) and must not replace professional "
              "engineering design or an official DPWH/LGU assessment.")


def disclaimer():
    st.divider()
    st.caption(DISCLAIMER)


def show_messages(errors=(), warnings=()):
    for msg in errors:
        st.error(msg, icon="🚫")
    for msg in warnings:
        st.warning(msg, icon="⚠️")


def status_banner(res):
    text = f"**{res['status']}** - {res['message']}"
    {"success": st.success, "warning": st.warning, "error": st.error}[res["severity"]](text, icon={
        "success": "✅", "warning": "⚠️", "error": "🚫"}[res["severity"]])


def fmt_duration(seconds):
    if seconds <= 0:
        return "0 min"
    return f"{seconds / 60:.1f} min ({seconds:,.0f} s)"
