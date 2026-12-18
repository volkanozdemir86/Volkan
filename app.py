import streamlit as st

st.set_page_config(page_title="Test", layout="wide")

try:
    from modules import db, luca_entegrasyon, ortak, ui
    ortak.klasorleri_olustur()
    db.baslat()
    luca_entegrasyon.sablon_hazirla()
    st.success("Modüller açıldı")
except Exception as e:
    st.error("Hata detayı:")
    st.exception(e)
