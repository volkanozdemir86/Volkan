"""Kurgan & Tek Düzen AI Denetim Sistemi - ana Streamlit uygulaması."""
import streamlit as st

st.set_page_config(page_title="Kurgan & Tek Düzen AI Denetim", page_icon="🧭", layout="wide")

from modules import db, luca_entegrasyon, ortak, ui  # noqa: E402

ortak.klasorleri_olustur()
db.baslat()
luca_entegrasyon.sablon_hazirla()
ui.tema()
ayar = ui.kenar_cubugu()

sekmeler = st.tabs([
    "🏢 Denetim Merkezi",
    "🤖 AI Kurgan Ajanı (1-999)",
    "⚖️ Canlı Mizan & Berat",
    "🧠 Yapay Zeka Hafızası",
    "🔗 Luca Fiş & Plan Aktarımı",
    "📁 Mükellef Arşivi",
])
with sekmeler[0]:
    ui.sayfa_genel_bakis()
with sekmeler[1]:
    ui.sayfa_kurgan(ayar)
with sekmeler[2]:
    ui.sayfa_mizan_hakimi(ayar)
with sekmeler[3]:
    ui.sayfa_ogrenme(ayar)
with sekmeler[4]:
    ui.sayfa_luca(ayar)
with sekmeler[5]:
    ui.sayfa_gecmis()