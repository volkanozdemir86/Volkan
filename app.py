"""Kurgan & Tek Düzen AI Denetim Sistemi - ana Streamlit uygulaması."""
import streamlit as st

st.set_page_config(
    page_title="Kurgan & Tek Düzen AI Denetim",
    page_icon=":material/balance:",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    from modules import db, luca_entegrasyon, ortak, ui  # noqa: E402

    ortak.klasorleri_olustur()
    db.baslat()
    luca_entegrasyon.sablon_hazirla()
    ayar = ui.kenar_cubugu()
except Exception as e:
    st.error("Uygulama açılışta durdu. Aşağıdaki detayı kopyalayıp paylaşabilirsin:")
    st.exception(e)
    st.stop()

sekmeler = st.tabs(
    [
        ":material/dashboard: Genel bakış",
        ":material/smart_toy: Kurgan ajanı",
        ":material/balance: Mizan hâkimi",
        ":material/school: Sürekli öğrenme",
        ":material/sync_alt: Luca",
        ":material/folder_shared: Mükellef arşivi",
    ]
)

with sekmeler[0]:
    ui.sayfa_genel_bakis(ayar)
with sekmeler[1]:
    ui.sayfa_kurgan(ayar)
with sekmeler[2]:
    ui.sayfa_mizan_hakimi(ayar)
with sekmeler[3]:
    ui.sayfa_ogrenme(ayar)
with sekmeler[4]:
    ui.sayfa_luca(ayar)
with sekmeler[5]:
    ui.sayfa_gecmis(ayar)
