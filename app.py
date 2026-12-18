"""Kurgan & Tek Düzen AI Denetim Sistemi - ana Streamlit uygulaması."""
import streamlit as st

st.set_page_config(
    page_title="Kurgan & Tek Düzen AI Denetim",
    page_icon=":material/balance:",
    layout="wide",
    initial_sidebar_state="expanded",
)

from modules import db, luca_entegrasyon, ortak, ui  # noqa: E402

ortak.klasorleri_olustur()
db.baslat()
luca_entegrasyon.sablon_hazirla()
ayar = ui.kenar_cubugu()

sekmeler = st.tabs(
    [
        ":material/dashboard: Genel bakış",
        ":material/smart_toy: Kurgan ajanı",
        ":material/balance: Mizan hâkimi",
        ":material/school: Sürekli öğrenme",
        ":material/sync_alt: Luca",
        ":material/folder_shared: Mükellef arşivi",
    ],
    key="ana_sekmeler",
    on_change="rerun",
)

if sekmeler[0].open:
    with sekmeler[0]:
        ui.sayfa_genel_bakis(ayar)
if sekmeler[1].open:
    with sekmeler[1]:
        ui.sayfa_kurgan(ayar)
if sekmeler[2].open:
    with sekmeler[2]:
        ui.sayfa_mizan_hakimi(ayar)
if sekmeler[3].open:
    with sekmeler[3]:
        ui.sayfa_ogrenme(ayar)
if sekmeler[4].open:
    with sekmeler[4]:
        ui.sayfa_luca(ayar)
if sekmeler[5].open:
    with sekmeler[5]:
        ui.sayfa_gecmis(ayar)
