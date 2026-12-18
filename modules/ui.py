"""Streamlit arayüzü: tema, bileşenler, ÜSTAD denetmen rehberi ve ekranlar.

Görsel kimlik `.streamlit/config.toml` üzerinden yönetilir. Arayüz özel CSS,
kaplama HTML veya iframe kullanmadan Streamlit'in yerel temel öğeleriyle kurulur.
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from . import analyzer, ayarlar, db, kurgan_motor, llm_client, ortak, rag
from . import luca_entegrasyon as luca
from . import surekli_ogrenme as ogren

_HERO_IKONLARI = {
    "Kurgan Motoru": ":material/travel_explore:",
    "Mizan Hâkimi": ":material/balance:",
    "Luca Entegrasyonu": ":material/sync_alt:",
    "Sürekli Öğrenme": ":material/school:",
    "Mükellef Arşivi": ":material/folder_shared:",
}

_KURAL_SIL_ETIKETI = "Sil"

_GECMIS_SUTUN_SIRASI = [
    "mukellef", "donem", "dosya_adi", "risk_skoru", "bulgu_sayisi", "olusturma",
]


def tema() -> None:
    """Tema `.streamlit/config.toml` dosyasından uygulanır (geriye dönük uyumluluk)."""
    return None


# ============================================================ piyasa verileri
@st.cache_data(ttl=300, show_spinner=False)
def _kur_bilgisi() -> dict:
    """USD/EUR/GBP -> TRY kurlarını birkaç ücretsiz kaynaktan sırayla dener."""
    import json as _json
    import urllib.request as _req

    kaynaklar = (
        "https://open.er-api.com/v6/latest/USD",
        "https://er-api.com",
        "https://api.frankfurter.app/latest?from=USD&to=TRY,EUR,GBP",
    )
    for url in kaynaklar:
        try:
            with _req.urlopen(url, timeout=4) as resp:
                data = _json.loads(resp.read().decode("utf-8"))
            rates = data.get("rates", {}) or {}
            usd = float(rates.get("TRY", 0) or 0)
            if usd <= 0:
                continue
            eur = float(rates.get("EUR", 0) or 0)
            gbp = float(rates.get("GBP", 0) or 0)
            return {
                "usd": usd,
                "eur": (usd / eur) if eur > 0 else 0.0,
                "gbp": (usd / gbp) if gbp > 0 else 0.0,
            }
        except Exception:
            continue
    return {"usd": 0.0, "eur": 0.0, "gbp": 0.0}


@st.cache_data(ttl=900, show_spinner=False)
def _altin_bilgisi(usd_try: float) -> float:
    """Gram altın fiyatını TL olarak döndürür (kaynaklar başarısızsa 0.0)."""
    import json as _json
    import urllib.request as _req

    try:
        with _req.urlopen("https://api.genelpara.com/embed/altin.json", timeout=4) as resp:
            data = _json.loads(resp.read().decode("utf-8"))
        for anahtar in ("GA", "GRA", "gram-altin", "gramaltin"):
            kayit = data.get(anahtar)
            if isinstance(kayit, dict):
                ham = kayit.get("alis") or kayit.get("satis") or kayit.get("price")
                if ham:
                    fiyat = float(str(ham).replace(",", "."))
                    if fiyat > 0:
                        return fiyat
    except Exception:
        pass
    for url in ("https://gold-api.com", "https://gold-api.com/price/XAU"):
        try:
            with _req.urlopen(url, timeout=4) as resp2:
                gdata = _json.loads(resp2.read().decode("utf-8"))
            ons = float(gdata.get("price", 0) or 0)
            if ons > 0 and usd_try > 0:
                return (ons / 31.1034768) * usd_try
        except Exception:
            continue
    return 0.0


# ============================================================ hoşgeldin ekranı
def hoşgeldin() -> None:
    kur = _kur_bilgisi()
    usd_val, eur_val, gbp_val = kur["usd"], kur["eur"], kur["gbp"]
    altin_val = _altin_bilgisi(usd_val)

    def _fiyat(deger: float, basamak: int) -> str:
        return f"{ortak.tr_bicim(deger, basamak)} ₺" if deger > 0 else "—"

    st.caption("Kurgan & Tek Düzen AI Denetim")
    st.title("Volkan Özdemir", icon=":material/balance:")
    st.caption("Mali denetim platformu · Tek Düzen Hesap Planı · E-Defter · Kurgan Denetim")

    k = st.columns(4)
    k[0].metric("USD/TRY", _fiyat(usd_val, 4), border=True)
    k[1].metric("EUR/TRY", _fiyat(eur_val, 4), border=True)
    k[2].metric("GBP/TRY", _fiyat(gbp_val, 4), border=True)
    k[3].metric("Gram altın", _fiyat(altin_val, 2), border=True)
    if usd_val <= 0:
        st.caption("Piyasa kaynaklarına şu an ulaşılamıyor; değerler birkaç dakika içinde yeniden denenecek.")
    elif altin_val <= 0:
        st.caption("Gram altın verisi şu an alınamıyor; diğer kurlar güncel.")


def hero(baslik: str, alt: str = "") -> None:
    st.title(baslik, icon=_HERO_IKONLARI.get(baslik, ":material/analytics:"))
    if alt:
        st.caption(alt)


def metrik(sutun, deger, etiket, yardim: str | None = None) -> None:
    sutun.metric(etiket, deger, border=True, help=yardim)


def kart(sutun, baslik, metin) -> None:
    with sutun.container(border=True, height="stretch"):
        st.markdown(f"**{baslik}**")
        st.markdown(metin)


def _ustad_mizan_ozeti() -> str:
    m = st.session_state.get("mizan")
    df = st.session_state.get("bulgu_df")
    if m is None:
        return "Henüz sisteme mizan yüklenmedi."
    d = st.session_state.get("denge", {})
    kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
    yuksek = int((df["Risk Seviyesi"] == "Yüksek").sum()) if df is not None and not df.empty else 0
    toplam = len(df) if df is not None else 0
    top_bulgular = ""
    if df is not None and not df.empty:
        top_bulgular = "; ".join(
            f"{r['Hesap Kodu']} ({r['Risk Seviyesi']}): {r['Bulgu']}"
            for _, r in df.head(6).iterrows()
        )
    return (
        f"Dosya: {st.session_state.get('mizan_adi', '-')}, "
        f"Borç Toplamı: {ortak.tr_bicim(d.get('borc', 0))} TL, "
        f"Dengeli mi: {'Evet' if d.get('dengeli') else 'Hayır'}, "
        f"Toplam Bulgu: {toplam} (Kritik: {kritik}, Yüksek: {yuksek}). "
        f"Öne çıkan bulgular: {top_bulgular}"
    )


def ustad_yonlendir(sayfa_kodu: str, ayar: dict | None = None) -> None:
    """Her sayfada o anki duruma göre Kıdemli Denetmen ÜSTAD'ın yönlendirmesini gösterir."""
    m = st.session_state.get("mizan")
    df = st.session_state.get("bulgu_df")
    fis_df = st.session_state.get("fis_df")
    yeni_h = st.session_state.get("yeni_hesaplar", {})
    bulgu_sayisi = len(df) if df is not None else 0

    if sayfa_kodu == "genel":
        if m is None:
            mesaj = (
                "Denetime başlamak için **Kurgan ajanı** sekmesine geçin ve Excel veya CSV mizan dosyanızı yükleyin. "
                "Tüm hesaplar 1'den 999'a kadar Tek Düzen Hesap Planı hiyerarşisine göre taranır."
            )
        else:
            kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
            mesaj = (
                f"**{st.session_state.get('mizan_adi')}** mizanı açık. Toplam **{bulgu_sayisi}** bulgu "
                f"(**{kritik} kritik**) tespit edildi. Düzeltme sonrası görünüm için **Mizan hâkimi** sekmesine geçin."
            )

    elif sayfa_kodu == "kurgan":
        if m is None:
            mesaj = (
                "Mizan dosyanızı yükleyin ve **Denetimi başlat** butonuna tıklayın. "
                "AI analizi için kenar çubuğunda API anahtarının kayıtlı olması gerekir."
            )
        else:
            kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
            yuksek = int((df["Risk Seviyesi"] == "Yüksek").sum()) if df is not None and not df.empty else 0
            mesaj = (
                f"Tarama tamamlandı. **{kritik} kritik**, **{yuksek} yüksek** riskli kalem tespit edildi. "
                "Bulgu tablosunu gözden geçirin; değişiklikleri kalıcı kural olarak öğretebilirsiniz."
            )

    elif sayfa_kodu == "hakim":
        mesaj = (
            "Mizan kod hiyerarşisine göre renklendirildi. **Kırmızı ve turuncu satırlar** TDHP'ye aykırı kalemleri gösterir. "
            "Düzeltme sonrası borç, alacak ve bakiye sütunlarından 191/391 KDV ile hazır değerlerin durumunu kontrol edin."
        )

    elif sayfa_kodu == "luca":
        if yeni_h and fis_df is None:
            mesaj = (
                "Önce **Luca hesap planı aktarımı** bölümündeki CSV dosyasını indirip Luca'ya aktarın. "
                "Ardından **Fişleri oluştur** butonuna basarak mahsup fişlerini üretin."
            )
        elif fis_df is not None:
            mesaj = (
                f"Toplam **{fis_df['Fiş No'].nunique()} adet** mahsup fişi hazır. "
                "**Luca fiş aktarımı** bölümünden Excel veya CSV dosyasını indirip aktarabilirsiniz."
            )
        else:
            mesaj = (
                "Mükellef adı ve vergi/TC kimlik numarasını kontrol edip **Fişleri oluştur** butonuna basın. "
                "Açıklamalar vergi incelemesi ve Kurgan kriterlerine uygun hazırlanır."
            )

    elif sayfa_kodu == "ogren":
        mesaj = (
            "Öğretilen kalıcı kurallar burada listelenir. Her kural sonraki denetimlerde otomatik uygulanır; "
            "artık geçerli olmayan bir kuralı tablodaki **Sil** butonuyla kaldırabilirsiniz."
        )

    elif sayfa_kodu == "gecmis":
        mesaj = (
            "Kayıtlı denetimleri burada inceleyebilir, bulgu tablosunu indirebilir veya kaydı silebilirsiniz. "
            "Yeni bir denetim için **Kurgan ajanı** sekmesini kullanın."
        )

    else:
        mesaj = "Size nasıl yardımcı olabilirim?"

    st.info(mesaj, icon=":material/school:", title="ÜSTAD · Kıdemli YMM ve denetim rehberi")

    with st.expander("ÜSTAD'a danış", icon=":material/forum:", expanded=False):
        st.session_state.setdefault("ustad_gecmis", [])
        for rol, icerik in st.session_state["ustad_gecmis"][-6:]:
            kim = "**Siz:**" if rol == "user" else "**ÜSTAD:**"
            st.markdown(f"{kim} {icerik}")

        c_soru, c_btn = st.columns([5, 1], vertical_alignment="bottom")
        soru = c_soru.text_input(
            "ÜSTAD'a sorunuzu yazın",
            placeholder="Örn. 108 kredi kartı alacak bakiyesini nasıl kapatmalıyız?",
            key=f"ustad_input_{sayfa_kodu}",
            label_visibility="collapsed",
        )
        if c_btn.button("Sor", key=f"ustad_btn_{sayfa_kodu}", icon=":material/send:", width="stretch") and soru.strip():
            st.session_state["ustad_gecmis"].append(("user", soru.strip()))
            if ayar and llm_client.hazir_mi(ayar):
                sistem = (
                    "Sen 'ÜSTAD' adında, Türkiye'de çalışan çok deneyimli bir Yeminli Mali Müşavir (YMM) ve "
                    "vergi başmüfettişi kökenli denetmensin. Kullanıcıya 'Volkan Üstadım' veya 'Üstadım' diye "
                    "hitap edersin. VUK, KVK, KDVK, Tek Düzen Hesap Planı ve KURGAN risk analizi konusunda "
                    "net, pratik, yevmiye maddesi örnekli ve doğrudan çözüm odaklı yönlendirme yaparsın."
                )
                baglam = rag.baglam_metni(soru.strip())
                kullanici_msg = (
                    f"[AKTİF MİZAN ÖZETİ]\n{_ustad_mizan_ozeti()}\n\n"
                    f"[MEVZUAT HAFIZASI]\n{baglam or '(yok)'}\n\n"
                    f"[KULLANICI SORUSU]\n{soru.strip()}"
                )
                try:
                    cevap = llm_client.sohbet(ayar, sistem, kullanici_msg)
                except llm_client.AIHata as e:
                    cevap = f"AI bağlantısında geçici bir sorun oluştu ({str(e)[:100]}). API ayarlarınızı kontrol edin."
            else:
                cevap = (
                    "AI bağlantısı kapalı. Kenar çubuğundan API anahtarınızı girip "
                    "'AI desteğini kullan' kutucuğunu işaretlerseniz mizanınızı yorumlayabilirim."
                )
            st.session_state["ustad_gecmis"].append(("ustad", cevap))
            st.rerun()


# ============================================================ kenar çubuğu
def _saglayici_degisti():
    s = st.session_state["ayar_saglayici"]
    st.session_state["ayar_adres"] = ayarlar.SAGLAYICILAR[s]["api_adresi"]
    st.session_state["ayar_model"] = ayarlar.SAGLAYICILAR[s]["model"]


def kenar_cubugu() -> dict:
    kayitli = ayarlar.yukle()
    for k, v in (("ayar_saglayici", kayitli["saglayici"]), ("ayar_adres", kayitli["api_adresi"]),
                 ("ayar_anahtar", kayitli["api_anahtari"]), ("ayar_model", kayitli["model"]),
                 ("ayar_sicaklik", float(kayitli["sicaklik"])), ("ayar_ai", bool(kayitli["ai_kullan"])),
                 ("ayar_kasa", float(kayitli["kasa_limiti"]))):
        st.session_state.setdefault(k, v)
    sb = st.sidebar
    sb.header("AI ayarları", icon=":material/tune:", divider=False)
    sb.caption("ÜSTAD ve denetim ajanı için sağlayıcı bağlantısı.")
    sb.selectbox("Sağlayıcı", list(ayarlar.SAGLAYICILAR), key="ayar_saglayici", on_change=_saglayici_degisti)
    sb.caption(ayarlar.SAGLAYICILAR[st.session_state["ayar_saglayici"]]["not"])
    sb.text_input("API adresi", key="ayar_adres")
    sb.text_input("API anahtarı", key="ayar_anahtar", type="password")
    sb.text_input("Model", key="ayar_model")
    sb.slider("Sıcaklık", 0.0, 1.0, key="ayar_sicaklik", step=0.05)
    sb.checkbox("AI desteğini kullan", key="ayar_ai")
    sb.number_input("Atıl kasa limiti (TL)", min_value=0.0, step=500.0, key="ayar_kasa")
    ayar = {"saglayici": st.session_state["ayar_saglayici"], "api_adresi": st.session_state["ayar_adres"],
            "api_anahtari": st.session_state["ayar_anahtar"], "model": st.session_state["ayar_model"],
            "sicaklik": st.session_state["ayar_sicaklik"], "ai_kullan": st.session_state["ayar_ai"],
            "kasa_limiti": st.session_state["ayar_kasa"]}
    c1, c2 = sb.columns(2)
    if c1.button("Kaydet", key="ayar_kaydet", icon=":material/save:", width="stretch"):
        ayarlar.kaydet(ayar)
        sb.success("Ayarlar kaydedildi.", icon=":material/check_circle:")
    if c2.button("Test et", key="ayar_test", icon=":material/science:", width="stretch"):
        ok, mesaj = llm_client.baglanti_test(ayar)
        (sb.success if ok else sb.error)(mesaj)
    sb.caption("ÜSTAD her ekranda mizan durumunu izler.")
    return ayar


# ============================================================ ortak tablo ayarları
def _gecmis_sutun_ayari() -> dict:
    return {
        "mukellef": st.column_config.TextColumn("Mükellef"),
        "donem": st.column_config.TextColumn("Dönem"),
        "dosya_adi": st.column_config.TextColumn("Dosya"),
        "risk_skoru": st.column_config.NumberColumn("Risk skoru", format="%.1f"),
        "bulgu_sayisi": st.column_config.NumberColumn("Bulgu", format="%d"),
        "olusturma": st.column_config.TextColumn("Kayıt zamanı"),
    }


def _gecmis_goster(g: pd.DataFrame) -> pd.DataFrame:
    goster = g.copy()
    for sutun in ("mukellef", "donem", "dosya_adi", "olusturma"):
        if sutun in goster.columns:
            goster[sutun] = goster[sutun].fillna("").astype(str)
    return goster


# ============================================================ genel bakış
def sayfa_genel_bakis(ayar: dict | None = None) -> None:
    hoşgeldin()
    ustad_yonlendir("genel", ayar)

    s = db.sayaclar()
    c = st.columns(4)
    metrik(c[0], s.get("denetim", 0), "Denetim sayısı")
    metrik(c[1], s.get("bulgu", 0), "Bulgu sayısı")
    metrik(c[2], s.get("kural", 0), "Öğrenilen kural")
    metrik(c[3], s.get("mevzuat", 0), "Mevzuat kaynağı")

    m = st.session_state.get("mizan")
    df_aktif = st.session_state.get("bulgu_df")
    if m is not None and df_aktif is not None:
        rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(
            m, df_aktif, st.session_state.get("duzeltmeler", {}), st.session_state.get("yeni_hesaplar", {})
        )
        st.subheader(f"Aktif mizan: {st.session_state.get('mizan_adi', '')}", icon=":material/description:")
        a1, a2, a3, a4 = st.columns(4)
        metrik(a1, f"{kurgan_motor.risk_skoru(df_aktif):.0f}/100", "Risk skoru")
        metrik(a2, f"{rapor['duzeltilen_fis_sayisi']} fiş", "Otomatik mahsup")
        metrik(a3, f"{rapor['cari_oran']}", "Cari oran")
        metrik(a4, f"{rapor['kaldirac']}", "Kaldıraç")

        g_sol, g_sag = st.columns([3, 2])
        with g_sol:
            with st.container(border=True, height="stretch"):
                st.markdown("**Hesap gruplarına göre bulgu dağılımı**")
                if not df_aktif.empty:
                    grup_adlari = {
                        "1": "1 Dönen Varlıklar", "2": "2 Duran Varlıklar",
                        "3": "3 Kısa Vadeli Borç", "4": "4 Uzun Vadeli Borç",
                        "5": "5 Özkaynaklar", "6": "6 Gelir Tablosu",
                        "7": "7 Maliyet Hesapları", "9": "9 Nazım Hesaplar",
                    }
                    g_seri = df_aktif["Hesap Kodu"].astype(str).str.strip().str[0].map(grup_adlari).fillna("Diğer")
                    g_sayim = g_seri.value_counts().rename_axis("Hesap Grubu").reset_index(name="Bulgu")
                    en_yuksek = g_sayim.iloc[0]
                    st.bar_chart(
                        g_sayim.set_index("Hesap Grubu"),
                        height=240,
                        color="#E3C16F",
                        alt=(
                            "Hesap gruplarına göre bulgu sayısı; en fazla bulgu "
                            f"{en_yuksek['Hesap Grubu']} grubunda ({int(en_yuksek['Bulgu'])})."
                        ),
                    )
                else:
                    st.caption("Riskli bulgu yok.")

        with g_sag:
            with st.container(border=True, height="stretch"):
                st.markdown("**E-Defter ve banka uygunluğu**")
                edef_rozet = (
                    ":green-badge[Hazır]" if rapor["edefter_uygun"] else ":orange-badge[Manuel kayıt bekliyor]"
                )
                banka_rozet = (
                    ":green-badge[Uygun]"
                    if rapor.get("banka_uygun")
                    else ":orange-badge[Kaldıraç sınırda]"
                )
                st.markdown(
                    f"- Taranan hesap: **{rapor['toplam_hesap']}** ({rapor['detay_hesap_sayisi']} muavin)\n"
                    f"- Kalan ters bakiye: **{rapor['ters_kalan_sayisi']}**\n"
                    f"- KDV ve maliyet açığı: **{rapor['kdv_kalan_sayisi'] + rapor['maliyet_kalan_sayisi']}**\n"
                    f"- E-Defter uygunluğu: {edef_rozet}\n"
                    f"- Banka uygunluğu: {banka_rozet}"
                )

    st.subheader("2026 mevzuat hatırlatmaları", icon=":material/event_note:")
    kU0, kU1 = st.columns(2)
    kart(kU0, "Kasa ve 131 adat", "Dönem sonu atıl kasa ve ortak cari hesapları sıfırlanmalı, emsal faiz faturalandırılmalıdır.")
    kart(kU1, "Binek oto %30 KKEG", "GVK md. 40 uyarınca yakıt, bakım ve amortisman giderlerinin %30'u 950/951 nazım hesaplarında izlenmelidir.")
    kA0, kA1 = st.columns(2)
    kart(kA0, "Finansman kısıtlaması", "Yabancı kaynağı özkaynağı aşan firmalarda 780 giderlerinin %10'u KKEG dikkate alınmalıdır.")
    kart(kA1, "E-Defter berat kontrolü", "191/391 KDV ve 6xx/7xx kapanış kayıtları tamamlanmadan GİB beratı oluşturulmamalıdır.")

    st.subheader("Son denetimler", icon=":material/history:")
    g = db.gecmis()
    if g.empty:
        st.caption("Henüz kayıtlı denetim yok. İlk denetim için Kurgan ajanı sekmesine geçin.")
    else:
        g_goster = _gecmis_goster(g.head(8))
        st.dataframe(
            g_goster,
            width="stretch",
            hide_index=True,
            column_order=_GECMIS_SUTUN_SIRASI,
            column_config=_gecmis_sutun_ayari(),
            alt=(
                f"Son {len(g_goster)} denetim kaydı: mükellef, dönem, dosya adı, risk skoru, "
                "bulgu sayısı ve kayıt zamanı."
            ),
        )


# ============================================================ kurgan motoru
def _bulgu_goster(ayar):
    df = st.session_state["bulgu_df"]
    d = st.session_state["denge"]
    bos = df.empty
    kritik = 0 if bos else int((df["Risk Seviyesi"] == "Kritik").sum())
    yuksek = 0 if bos else int((df["Risk Seviyesi"] == "Yüksek").sum())
    orta = 0 if bos else int((df["Risk Seviyesi"] == "Orta").sum())

    c = st.columns(5)
    metrik(c[0], len(df), "Bulgu")
    metrik(c[1], kritik, "Kritik")
    metrik(c[2], yuksek, "Yüksek")
    metrik(c[3], orta, "Orta")
    metrik(c[4], f"{kurgan_motor.risk_skoru(df):.0f}", "Risk skoru")

    if d["dengeli"]:
        st.success(f"Mizan dengeli. Borç ve alacak toplamı: {ortak.tr_bicim(d['borc'])} TL", icon=":material/check_circle:")
    else:
        st.error(f"Mizan dengesiz. Fark: {ortak.tr_bicim(d['fark'])} TL", icon=":material/error:")
    for u in st.session_state["mizan_uyari"]:
        st.caption(u)
    for h in st.session_state.get("ai_hata", []):
        st.warning(f"AI uyarısı: {h}", icon=":material/warning:")

    rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(
        st.session_state["mizan"], df, st.session_state.get("duzeltmeler", {}), st.session_state.get("yeni_hesaplar", {})
    )
    st.subheader("Otonom TDHP denetim ajanı", icon=":material/smart_toy:")
    a1, a2, a3, a4 = st.columns(4)
    kart(a1, "TDHP tarama", f"{rapor['toplam_hesap']} hesap tarandı.")
    kart(a2, "Karşılık ve virman", f"{rapor['duzeltilen_fis_sayisi']} mahsup fişi oluşturuldu.")
    kart(a3, "1-999 otokontrol", f"Ters bakiye: {rapor['ters_kalan_sayisi']} · KDV/maliyet açığı: {rapor['kdv_kalan_sayisi'] + rapor['maliyet_kalan_sayisi']}")
    kart(a4, "Nihai uygunluk", f"Cari oran: {rapor['cari_oran']} · Kaldıraç: {rapor['kaldirac']}")

    eksik_listesi = rapor.get("fissiz_uyarilar", [])
    if rapor["edefter_uygun"] and rapor["banka_uygun"]:
        st.success("Mizan E-Defter'e ve bankaya gönderilmeye tam uygundur.", icon=":material/verified:")
    elif rapor["tdhp_uygun"] and not eksik_listesi:
        st.warning(
            f"E-Defter'e uygun; banka kredi riski: kaldıraç oranı ({rapor['kaldirac']}) yüksek.",
            icon=":material/warning:",
        )
    elif rapor["tdhp_uygun"] and eksik_listesi:
        st.warning(
            f"TDHP hesapları kapatıldı ancak {len(eksik_listesi)} adet manuel kayıt eksik.",
            icon=":material/warning:",
        )
    else:
        nedenler = []
        if rapor.get("gelir_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['gelir_kalan_sayisi']} adet 6xx gelir tablosu hesabı kapatılmamış")
        if rapor.get("kdv_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['kdv_kalan_sayisi']} adet KDV hesabı açık")
        if rapor.get("maliyet_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['maliyet_kalan_sayisi']} adet maliyet hesabı yansıtılmamış")
        if rapor.get("ters_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['ters_kalan_sayisi']} adet ters bakiye kalmış")
        if eksikler := rapor.get("fissiz_uyarilar", []):
            nedenler.append("Belge/kayıt bekleyen bulgular: " + " · ".join(eksikler[:5]))
        if rapor.get("kaldirac", 0) > 2.5:
            nedenler.append(f"Kaldıraç oranı ({rapor['kaldirac']}) yüksek")
        if not nedenler:
            nedenler.append("TDHP uygunluk kontrolleri henüz tamamlanmadı")
        st.warning(
            "\n".join(f"- {n}" for n in nedenler),
            icon=":material/warning:",
            title="E-Defter / banka onayı için tamamlanması gerekenler",
        )

    st.subheader("Bulgu tablosu", icon=":material/edit_note:")
    st.caption(
        "Risk seviyesi, bulgu, dayanak, ceza türü ve çözüm kararını düzenleyebilirsiniz. "
        "Değişiklikleri kalıcı kural olarak öğretebilirsiniz."
    )
    duz = st.data_editor(
        df,
        key="bulgu_editor",
        hide_index=True,
        width="stretch",
        num_rows="fixed",
        disabled=["Bulgu No", "Hesap Kodu", "Hesap Adı", "Kaynak"],
        column_config={
            "Risk Seviyesi": st.column_config.SelectboxColumn(options=kurgan_motor.RISKLER),
            "Detay Açıklama": st.column_config.TextColumn(width="large"),
            "Bulgu": st.column_config.TextColumn(width="large"),
        },
        alt=(
            f"Denetim bulguları tablosu: {len(df)} bulgu; {kritik} kritik, {yuksek} yüksek "
            f"ve {orta} orta riskli kalem içeriyor."
        ),
    )
    st.session_state["bulgu_df"] = duz
    degisen = ogren.degisiklikleri_bul(st.session_state["bulgu_orj"], duz, "Bulgu No", ogren.BULGU_ALANLARI)
    if degisen:
        st.success(f"{len(degisen)} alanda değişiklik algılandı. Kalıcı kural olarak öğretmek için aşağıdaki butonu kullanın.")
    if st.button(
        "Değişiklikleri kalıcı kural olarak öğret",
        key="ogren_bulgu",
        icon=":material/school:",
        disabled=not bool(degisen),
    ):
        n = ogren.kaydet(degisen, "kurgan")
        st.session_state["bulgu_orj"] = duz.copy()
        st.success(f"{n} kural kaydedildi; sonraki denetimlerde otomatik uygulanacak.")

    b1, b2 = st.columns(2)
    b1.download_button(
        "CSV indir",
        duz.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "Kurgan_Denetim_Sonucu.csv",
        "text/csv",
        icon=":material/download:",
        width="stretch",
    )
    if b2.button("Geçmişe kaydet", icon=":material/archive:", width="stretch"):
        db.gecmis_ekle(
            st.session_state.get("muk_ad") or "Adsız mükellef",
            st.session_state.get("muk_donem", ""),
            st.session_state.get("mizan_adi", ""),
            kurgan_motor.risk_skoru(duz),
            duz,
        )
        st.success("Denetim geçmişe kaydedildi.", icon=":material/check_circle:")


def sayfa_kurgan(ayar: dict) -> None:
    hero("Kurgan Motoru", "Mizan yükleyin; tüm hesaplar Tek Düzen Hesap Planı'na göre taranır.")
    ustad_yonlendir("kurgan", ayar)
    ai_hazir = llm_client.hazir_mi(ayar)
    with st.container(border=True):
        dosya = st.file_uploader(
            "Mizan dosyası (Excel veya CSV)",
            type=["xlsx", "xls", "xlsm", "csv"],
            key="mizan_dosya",
            help="Tek Düzen Hesap Planı hesap kodlarını içeren mizan dosyanızı seçin.",
        )
        ai_acik = st.checkbox(
            "AI ile tam mizan okuma",
            value=ai_hazir,
            disabled=not ai_hazir,
            help="Kenar çubuğunda API anahtarı girili ve 'AI desteğini kullan' işaretli olmalıdır.",
        )
        baslat = st.button(
            "Denetimi başlat",
            type="primary",
            icon=":material/play_arrow:",
            disabled=dosya is None,
            width="stretch",
        )
    if baslat:
        try:
            m = analyzer.mizan_oku(dosya.getvalue(), dosya.name)
        except Exception as e:
            st.error(f"Mizan okunamadı: {e}", icon=":material/error:")
            return
        df, duzeltmeler, motor = kurgan_motor.denetle(m, ayar)
        ai_hatalar = []
        if ai_acik:
            ilerleme = st.progress(0.0, "AI hazırlanıyor...")
            ai_liste, ai_hatalar = kurgan_motor.ai_denetim(
                m, ayar, ogren.prompt_metni(), rag.baglam_metni,
                lambda oran, mesaj: ilerleme.progress(min(oran, 1.0), mesaj))
            ilerleme.empty()
            df = kurgan_motor.ai_bulgulari_birlestir(df, ai_liste)
        df, uygulanan = ogren.kurallari_uygula(df, "kurgan")
        st.session_state.update({
            "mizan": m, "mizan_adi": dosya.name, "bulgu_df": df, "bulgu_orj": df.copy(),
            "duzeltmeler": duzeltmeler, "yeni_hesaplar": dict(motor._yeni), "denge": analyzer.denge_kontrol(m),
            "mizan_uyari": m.uyarilar, "ai_hata": ai_hatalar, "fis_df": None, "fis_orj": None})
        if uygulanan:
            st.toast(f"{uygulanan} alanda öğrenilmiş kural uygulandı.")
        st.rerun()
    if st.session_state.get("bulgu_df") is not None:
        _bulgu_goster(ayar)
    else:
        st.caption("Henüz denetim yapılmadı. Mizan dosyanızı yükleyip Denetimi başlat butonuna basın.")


# ============================================================ mizan hâkimi
def _mh_bakiye(m, kodlar, taraf="borc"):
    y = m.yapraklar
    alt = y[y["k3"].isin(kodlar) | y["k3"].apply(lambda k: any(k.startswith(x) for x in kodlar))]
    return float(alt["bakiye"].sum()) if taraf == "borc" else float(-alt["bakiye"].sum())


def _mizan_satirlarini_renklendir(row):
    durum = row["Denetim Durumu"]
    renk_haritasi = {
        "Kritik": "background-color: #3B1D24; color: #FECACA; font-weight: 600;",
        "Yüksek": "background-color: #3A2A18; color: #FED7AA; font-weight: 600;",
        "Orta": "background-color: #33301A; color: #FDE68A;",
        "Düşük": "background-color: #152A40; color: #BFDBFE;",
        "Yeni Hesap": "background-color: #123326; color: #A7F3D0; font-weight: 600;",
    }
    stil = renk_haritasi.get(durum, "")
    if row["Seviye"] in ("Ana Grup", "Ana Hesap") and not stil:
        stil = "background-color: #1B2740; color: #E6EDF7; font-weight: 700;"
    return [stil] * len(row)


def sayfa_mizan_hakimi(ayar: dict) -> None:
    hero("Mizan Hâkimi", "Kod hiyerarşisi denetimi ve düzeltme sonrası mizan görünümü.")
    ustad_yonlendir("hakim", ayar)
    if st.session_state.get("mizan") is None:
        st.info("Önce Kurgan ajanı sekmesinde bir mizan denetleyin.", icon=":material/info:")
        return

    m = st.session_state["mizan"]
    df_denetim = st.session_state.get("bulgu_df", pd.DataFrame())
    duzeltmeler = st.session_state.get("duzeltmeler", {})
    yeni_hesaplar = st.session_state.get("yeni_hesaplar", {})

    st.subheader("Canlı mizan denetimi", icon=":material/table_view:")
    sim_df = kurgan_motor.mizan_hiyerarsi_ve_simulasyon(m, df_denetim, duzeltmeler, yeni_hesaplar)

    f1, f2, f3 = st.columns([2.3, 2.8, 2.2], vertical_alignment="bottom")
    filtre_durum = f1.multiselect(
        "Duruma göre filtrele",
        ["Kritik", "Yüksek", "Orta", "Düşük", "Yeni Hesap", "Uygun"],
        default=["Kritik", "Yüksek", "Orta", "Düşük", "Yeni Hesap", "Uygun"],
        key="mh_filtre_durum",
    )
    sadece_yaprak = f2.checkbox("Sadece muavin hesaplar", value=False, key="mh_sadece_yaprak")
    arama = f3.text_input("Hesap kodu veya adı ara", placeholder="ör. 100, 120, KASA...")

    goster_df = sim_df[sim_df["Denetim Durumu"].isin(filtre_durum)].copy()
    if sadece_yaprak:
        goster_df = goster_df[goster_df["Seviye"] == "Muavin/Detay"]
    if arama.strip():
        q = arama.strip().lower()
        goster_df = goster_df[
            goster_df["Hesap Kodu"].str.lower().str.contains(q, na=False)
            | goster_df["Hesap Adı"].str.lower().str.contains(q, na=False)
        ]

    st.caption(
        "Renkler: kırmızı kritik TDHP aykırılığı · turuncu yüksek risk · sarı orta risk · "
        "mavi düşük risk · yeşil düzeltme için açılan yeni hesap."
    )
    st.dataframe(
        goster_df.style.apply(_mizan_satirlarini_renklendir, axis=1).format({
            "Mevcut Borç": "{:,.2f}",
            "Mevcut Alacak": "{:,.2f}",
            "Mevcut Bakiye": "{:,.2f}",
            "Düzeltme Sonrası Borç": "{:,.2f}",
            "Düzeltme Sonrası Alacak": "{:,.2f}",
            "Düzeltme Sonrası Bakiye": "{:,.2f}",
        }),
        width="stretch",
        hide_index=True,
        height=460,
        alt=(
            f"Düzeltme öncesi ve sonrası mizan satırları: {len(goster_df)} hesap görüntüleniyor. "
            "Risk durumu hem renkle hem Denetim Durumu sütunundaki metinle belirtilir."
        ),
    )

    st.download_button(
        "Öncesi / sonrası mizanı indir (CSV)",
        sim_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "Duzeltme_Sonrasi_Mizan_Karsilastirma.csv",
        "text/csv",
        icon=":material/download:",
    )

    rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(m, df_denetim, duzeltmeler, yeni_hesaplar)
    yaprak_sim = sim_df[sim_df["Seviye"] == "Muavin/Detay"].copy()
    yaprak_sim["temiz_kod"] = yaprak_sim["Hesap Kodu"].astype(str).str.replace(r"\s+", "", regex=True)
    yaprak_sim["k3"] = yaprak_sim["temiz_kod"].apply(ortak.kod3)
    yaprak_sim["net"] = yaprak_sim.apply(
        lambda r: r["Düzeltme Sonrası Bakiye"] if r["Düzeltme Sonrası Yön"] == "B"
        else (-r["Düzeltme Sonrası Bakiye"] if r["Düzeltme Sonrası Yön"] == "A" else 0.0),
        axis=1,
    )

    def _sim_bakiye(kodlar, taraf="borc"):
        alt = yaprak_sim[yaprak_sim["k3"].isin(kodlar)]
        return float(alt["net"].sum()) if taraf == "borc" else float(-alt["net"].sum())

    dv = _sim_bakiye([str(i) for i in range(100, 200)], "borc")
    duran = _sim_bakiye([str(i) for i in range(200, 300)], "borc")
    aktif = dv + duran
    kvb = _sim_bakiye([str(i) for i in range(300, 400)], "alacak")
    uvb = _sim_bakiye([str(i) for i in range(400, 500)], "alacak")
    ozk = _sim_bakiye([str(i) for i in range(500, 600)], "alacak")
    stok = _sim_bakiye(["150", "151", "152", "153", "154", "155", "156", "157", "158"], "borc")
    nakit = _sim_bakiye(["100", "101", "102", "103", "108"], "borc")
    alacak = _sim_bakiye(["120", "121", "122", "126", "127", "128", "129"], "borc")

    oranlar = []

    def ekle(ad, deger, esik, yon, aciklama):
        if deger is None:
            durum = "HESAPLANAMADI"
        elif yon == "ust":
            if deger >= esik:
                durum = "UYGUN"
            elif deger >= esik * 0.7:
                durum = "RİSKLİ"
            else:
                durum = "KRİTİK"
        else:
            if deger <= esik:
                durum = "UYGUN"
            elif deger <= esik * 1.3:
                durum = "RİSKLİ"
            else:
                durum = "KRİTİK"
        oranlar.append({
            "Oran": ad,
            "Değer": None if deger is None else round(deger, 2),
            "Eşik": esik,
            "Durum": durum,
            "Açıklama": aciklama,
        })

    ekle("Cari Oran", dv / kvb if kvb else None, 1.0, "ust", "Dönen Varlıklar / Kısa Vadeli Borçlar")
    ekle("Asit-Test Oranı", (dv - stok) / kvb if kvb else None, 0.8, "ust", "(Dönen Varlıklar - Stoklar) / Kısa Vadeli Borçlar")
    ekle("Nakit Oranı", nakit / kvb if kvb else None, 0.2, "ust", "Hazır Değerler / Kısa Vadeli Borçlar")
    ekle("Kaldıraç", (kvb + uvb) / ozk if ozk else None, 2.0, "alt", "Borçlar / Özkaynaklar — düşük olması beklenir")
    ekle("Özkaynak Oranı", ozk / aktif if aktif else None, 0.3, "ust", "Özkaynaklar / Toplam Aktif")
    ekle("Net İşletme Sermayesi", dv - kvb, 0.0, "ust", "Dönen Varlıklar - Kısa Vadeli Borçlar")
    ekle("Ticari Alacak / Dönen Varlık", alacak / dv if dv else None, 0.5, "alt", "Tahsilat riski göstergesi")

    oran_df = pd.DataFrame(oranlar)
    oran_renk = {
        "UYGUN": "background-color: #123326; color: #A7F3D0; font-weight: 600;",
        "RİSKLİ": "background-color: #33301A; color: #FDE68A; font-weight: 600;",
        "KRİTİK": "background-color: #3B1D24; color: #FECACA; font-weight: 600;",
        "HESAPLANAMADI": "background-color: #1B2740; color: #94A3B8;",
    }

    def _oran_renk(row):
        return [oran_renk.get(row["Durum"], "")] * len(row)

    eksik_oranlar = oran_df[oran_df["Durum"] != "UYGUN"]
    uygun_sayisi = len(oran_df) - len(eksik_oranlar)
    st.subheader("Düzeltme sonrası finansal oranlar", icon=":material/query_stats:")
    st.dataframe(
        oran_df.style.apply(_oran_renk, axis=1).format({"Değer": "{:,.2f}", "Eşik": "{:,.2f}"}, na_rep="-"),
        width="stretch",
        hide_index=True,
        alt=(
            f"Düzeltme sonrası {len(oran_df)} finansal orandan {uygun_sayisi} tanesi uygun; "
            f"{len(eksik_oranlar)} tanesi eşik dışında veya hesaplanamadı."
        ),
    )
    st.download_button(
        "Finansal oranları indir (CSV)",
        oran_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "Finansal_Oranlar.csv",
        "text/csv",
        icon=":material/download:",
        width="stretch",
    )

    if eksik_oranlar.empty:
        st.success("Tüm finansal oranlar eşik değerlerini karşılıyor.", icon=":material/check_circle:")
    else:
        st.warning(
            "Eşiği karşılamayan oranlar: "
            + " | ".join(f"{r['Oran']} ({r['Durum']})" for _, r in eksik_oranlar.iterrows()),
            icon=":material/warning:",
        )

    st.subheader("Denetim ajanı uygunluk özeti", icon=":material/verified_user:")
    o1, o2, o3, o4 = st.columns(4)
    kart(o1, "TDHP uygunluk", "Tam" if rapor.get("tdhp_uygun") else "Eksik kayıt var")
    kart(o2, "E-Defter uygunluk", "Hazır" if rapor.get("edefter_uygun") else "Manuel kayıt bekliyor")
    kart(o3, "Banka uygunluk", "Uygun" if rapor.get("banka_uygun") else "Kaldıraç veya cari oran sınırda")
    kart(o4, "Otomatik mahsup", f"{rapor.get('duzeltilen_fis_sayisi', 0)} fiş")


# ============================================================ luca entegrasyonu
def _fis_uretici_bul():
    """Eski imzayla fiş üreten bir fonksiyon varsa onu döndürür (ileriye dönük uyumluluk)."""
    for mod in (luca, kurgan_motor):
        for ad in ("fisleri_olustur", "fis_olustur", "mahsup_fisleri_olustur", "fisleri_hazirla", "fis_uret"):
            fn = getattr(mod, ad, None)
            if callable(fn):
                return fn
    return None


def _luca_mahsup_fisleri(ayar: dict | None) -> tuple[pd.DataFrame | None, str]:
    """Denetimde üretilen düzeltme fişlerinden Luca'ya aktarılabilir mahsup fişi tablosu üretir."""
    duzeltmeler = st.session_state.get("duzeltmeler", {}) or {}
    bulgu_df = st.session_state.get("bulgu_df")
    aktif = None
    if bulgu_df is not None and not bulgu_df.empty and "Bulgu No" in bulgu_df.columns:
        aktif = set(pd.to_numeric(bulgu_df["Bulgu No"], errors="coerce").dropna().astype(int))
    fisler: list[tuple[int, dict]] = []
    for b_no, d in duzeltmeler.items():
        try:
            no = int(b_no)
        except (TypeError, ValueError):
            continue
        if aktif is not None and no not in aktif:
            continue
        satirlar = d.get("satirlar") or []
        if not satirlar:
            continue
        fisler.append((no, {
            "aciklama": str(d.get("aciklama") or ""),
            "satirlar": [
                {
                    "kod": str(s["kod"]),
                    "ad": str(s.get("ad") or ""),
                    "borc": round(float(s.get("borc") or 0.0), 2),
                    "alacak": round(float(s.get("alacak") or 0.0), 2),
                }
                for s in satirlar
            ],
        }))
    fisler.sort(key=lambda x: x[0])
    if not fisler:
        return None, "Bu denetimde mahsup fişine dönüşecek düzeltme kaydı yok."
    tablo, durum = luca.fis_df_olustur(
        [f for _, f in fisler],
        date.today(),
        ayar or {},
        ogren.prompt_metni(),
        st.session_state.get("muk_ad", ""),
        st.session_state.get("muk_vkn", ""),
    )
    return tablo, durum


def sayfa_luca(ayar: dict | None = None) -> None:
    hero("Luca Entegrasyonu", "Hesap planı aktarımı ve mahsup fişleri.")
    ustad_yonlendir("luca", ayar)
    if st.session_state.get("mizan") is None:
        st.info("Önce Kurgan ajanı sekmesinde bir mizan denetleyin.", icon=":material/info:")
        return

    mizan = st.session_state["mizan"]
    yeni_h = st.session_state.get("yeni_hesaplar", {}) or {}

    st.subheader("1 · Luca hesap planı aktarımı", icon=":material/file_download:")
    if yeni_h:
        try:
            hp_df = luca.hesap_plani_df(yeni_h, getattr(mizan, "kodlar", None) or set())
        except Exception:
            hp_df = pd.DataFrame(
                [{"Hesap Kodu*": str(k), "Hesap Adı*": str(v)}
                 for k, v in sorted(yeni_h.items(), key=lambda kv: str(kv[0]))]
            )
        st.dataframe(
            hp_df,
            width="stretch",
            hide_index=True,
            alt=f"Luca'ya aktarılacak {len(hp_df)} yeni hesap: hesap kodu ve hesap adı.",
        )
        try:
            hp_csv = luca.hesap_plani_csv(hp_df)
        except Exception:
            hp_csv = hp_df.to_csv(index=False, sep=";").encode("utf-8-sig")
        st.download_button(
            "Hesap planını indir (CSV)",
            hp_csv,
            "Luca_Hesap_Plani_Aktarimi.csv",
            "text/csv",
            icon=":material/download:",
            width="stretch",
        )
    else:
        st.caption("Düzeltme için açılması gereken yeni hesap yok.")

    st.subheader("2 · Mahsup fişleri", icon=":material/receipt_long:")
    st.session_state.setdefault("muk_ad", "")
    st.session_state.setdefault("muk_vkn", "")
    st.session_state.setdefault("muk_donem", "")
    m1, m2, m3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    m1.text_input("Mükellef adı veya ünvanı", key="muk_ad")
    m2.text_input("Vergi veya TC kimlik numarası", key="muk_vkn")
    m3.text_input("Dönem", key="muk_donem", placeholder="2026")

    if st.button("Fişleri oluştur", type="primary", icon=":material/receipt_long:", width="stretch", key="fis_olustur"):
        st.session_state.pop("fis_dogrulama", None)
        uretici = _fis_uretici_bul()
        sonuc = None
        durum = ""
        hata_oldu = False
        try:
            with st.spinner("Mahsup fişleri hazırlanıyor..."):
                if uretici is not None:
                    for deneme in (
                        lambda: uretici(mizan, st.session_state.get("duzeltmeler", {}), yeni_h),
                        lambda: uretici(mizan),
                        lambda: uretici(),
                    ):
                        try:
                            sonuc = deneme()
                            break
                        except TypeError:
                            continue
                else:
                    sonuc, durum = _luca_mahsup_fisleri(ayar)
        except Exception as e:
            hata_oldu = True
            st.error(f"Fişler hazırlanırken hata oluştu: {e}", icon=":material/error:")
        if not hata_oldu:
            if isinstance(sonuc, pd.DataFrame) and not sonuc.empty:
                st.session_state["fis_df"] = sonuc
                st.session_state["fis_orj"] = sonuc.copy()
                if set(luca.FIS_SUTUNLARI).issubset(sonuc.columns):
                    st.session_state["fis_dogrulama"] = list(luca.dogrula(sonuc))
                if durum:
                    st.toast(durum, icon=":material/receipt_long:")
            elif isinstance(sonuc, (list, tuple)) and sonuc:
                df = pd.DataFrame(list(sonuc))
                st.session_state["fis_df"] = df
                st.session_state["fis_orj"] = df.copy()
            else:
                st.info(durum or "Fiş üretici bir tablo döndürmedi.", icon=":material/info:")

    fis_df = st.session_state.get("fis_df")
    if fis_df is not None and not fis_df.empty:
        fis_sayisi = fis_df["Fiş No"].nunique() if "Fiş No" in fis_df.columns else len(fis_df)
        st.markdown(f"**{fis_sayisi} adet mahsup fişi hazır.**")
        luca_sutunlari = set(luca.FIS_SUTUNLARI).issubset(fis_df.columns)
        st.dataframe(
            fis_df,
            width="stretch",
            hide_index=True,
            height=380,
            column_config=(
                {
                    "Fiş Tarihi": st.column_config.DateColumn("Fiş Tarihi", format="DD.MM.YYYY"),
                    "Evrak Tarihi": st.column_config.DateColumn("Evrak Tarihi", format="DD.MM.YYYY"),
                    "Borç": st.column_config.NumberColumn("Borç", format="%.2f"),
                    "Alacak": st.column_config.NumberColumn("Alacak", format="%.2f"),
                }
                if luca_sutunlari
                else None
            ),
            alt=f"{fis_sayisi} adet mahsup fişinin hesap satırları ve tutarları.",
        )
        hatalar = st.session_state.get("fis_dogrulama") or []
        if hatalar:
            with st.expander(f"Luca doğrulama uyarıları ({len(hatalar)})", icon=":material/warning:"):
                st.markdown("\n".join(f"- {h}" for h in hatalar[:25]))
        elif luca_sutunlari:
            st.caption("Luca doğrulaması: borç-alacak dengesi ve zorunlu alanlar uygun.")
        b1, b2 = st.columns(2)
        try:
            csv_verisi = luca.fis_csv(fis_df)
        except Exception:
            csv_verisi = fis_df.to_csv(index=False, sep=";").encode("utf-8-sig")
        b1.download_button(
            "Fişleri CSV indir",
            csv_verisi,
            "Luca_Fis_Aktarimi.csv",
            "text/csv",
            icon=":material/download:",
            width="stretch",
        )
        try:
            xlsx_verisi = luca.fis_xlsx(fis_df)
            b2.download_button(
                "Fişleri Excel indir",
                xlsx_verisi,
                "Luca_Fis_Aktarimi.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                icon=":material/download:",
                width="stretch",
            )
        except Exception as e:
            b2.caption(f"Excel üretilemedi ({e}); CSV dosyasını kullanabilirsiniz.")


# ============================================================ sürekli öğrenme
def sayfa_ogrenme(ayar: dict | None = None) -> None:
    hero("Sürekli Öğrenme", "Öğretilen kalıcı kurallar ve AI prompt hafızası.")
    ustad_yonlendir("ogren", ayar)

    try:
        s = db.sayaclar()
    except Exception:
        s = {}
    m1, m2, m3 = st.columns(3)
    metrik(m1, s.get("kural", 0), "Kalıcı kural")
    metrik(m2, s.get("bulgu", 0), "Toplam bulgu")
    metrik(m3, s.get("mevzuat", 0), "Mevzuat kaynağı")

    kural_verisi = None
    for ad in ("kural_listesi", "tum_kurallar", "kurallari_getir", "kurallari", "kurallar"):
        nesne = getattr(ogren, ad, None)
        if nesne is None:
            continue
        try:
            kural_verisi = nesne() if callable(nesne) else nesne
        except Exception:
            continue
        if kural_verisi is not None:
            break
    if kural_verisi is None:
        kural_verisi = db.kurallar()

    if isinstance(kural_verisi, pd.DataFrame):
        goster_df = kural_verisi
    elif isinstance(kural_verisi, dict):
        goster_df = pd.DataFrame([{"Alan": k, "Değer": v} for k, v in kural_verisi.items()])
    elif isinstance(kural_verisi, (list, tuple)):
        try:
            goster_df = pd.DataFrame(list(kural_verisi))
        except Exception:
            goster_df = pd.DataFrame()
    else:
        goster_df = pd.DataFrame()

    st.subheader("Öğrenilen kalıcı kurallar", icon=":material/rule:")
    if goster_df.empty:
        st.caption(
            "Henüz kayıtlı kural yok. Kurgan ajanı sekmesindeki bulgu tablosunu düzenleyip "
            "kalıcı kural olarak öğretebilirsiniz."
        )
    else:
        kural_tablo = goster_df.copy()
        if "id" in kural_tablo.columns:
            kural_tablo.insert(0, "Sil", _KURAL_SIL_ETIKETI)
            etiketler = {
                "kural_metni": "Kural", "kaynak": "Kaynak", "hesap_kodu": "Hesap kodu",
                "alan": "Alan", "eski_deger": "Eski değer", "yeni_deger": "Yeni değer",
                "olusturma": "Kayıt zamanı",
            }
            sutun_ayari = {
                "Sil": st.column_config.ButtonColumn(
                    "İşlem", type="tertiary", key="kural_sil_click", help="Bu kuralı sil", pinned=True
                ),
            }
            for anahtar, etiket in etiketler.items():
                if anahtar in kural_tablo.columns:
                    sutun_ayari[anahtar] = (
                        st.column_config.TextColumn(etiket, width="large") if anahtar == "kural_metni"
                        else st.column_config.TextColumn(etiket)
                    )
            sutun_sirasi = [c for c in ["Sil", *etiketler] if c in kural_tablo.columns]
            st.dataframe(
                kural_tablo,
                width="stretch",
                hide_index=True,
                height=min(440, 40 + 35 * len(kural_tablo)),
                column_order=sutun_sirasi,
                column_config=sutun_ayari,
                alt=f"Öğrenilen {len(kural_tablo)} kalıcı kural: kural metni, kaynak, hesap kodu ve değişen alan bilgileri.",
            )
            tiklama = st.session_state.get("kural_sil_click")
            if tiklama is not None:
                try:
                    satir = int(tiklama["row"] if isinstance(tiklama, dict) else tiklama.row)
                    kural_id = int(kural_tablo.iloc[satir]["id"])
                    db.kural_sil(kural_id)
                    st.toast("Kural silindi.", icon=":material/delete:")
                    st.rerun()
                except Exception as e:
                    st.error(f"Kural silinemedi: {e}", icon=":material/error:")

            with st.expander("Tüm kuralları sil", icon=":material/delete_forever:"):
                st.caption("Bu işlem geri alınamaz; tüm kalıcı kurallar silinir.")
                onay = st.checkbox("Tüm kuralları silmek istediğimi onaylıyorum", key="kural_toplu_sil_onay")
                if st.button("Tüm kuralları sil", icon=":material/delete:", disabled=not onay, key="kural_toplu_sil"):
                    for kid in kural_tablo["id"].tolist():
                        db.kural_sil(int(kid))
                    st.session_state.pop("kural_toplu_sil_onay", None)
                    st.toast("Tüm kurallar silindi.", icon=":material/delete:")
                    st.rerun()
        else:
            st.dataframe(
                kural_tablo,
                width="stretch",
                hide_index=True,
                alt=f"Öğrenilen {len(kural_tablo)} kalıcı kural.",
            )

    st.subheader("AI prompt hafızası", icon=":material/psychology:")
    try:
        metin = (ogren.prompt_metni() or "").strip()
    except Exception as e:
        metin = ""
        st.warning(f"Prompt hafızası okunamadı: {e}", icon=":material/warning:")
    if metin:
        st.code(metin, language="markdown")
        st.download_button(
            "Kural hafızasını indir (TXT)",
            metin.encode("utf-8-sig"),
            "Ogrenilmis_Kurallar.txt",
            "text/plain",
            icon=":material/download:",
            width="stretch",
        )
    else:
        st.caption("Henüz AI'ya öğretilmiş bir kural yok.")


# ============================================================ mükellef arşivi
def _arsiv_sil_tiklandi(kayit_id: int) -> None:
    """Arşiv kaydını siler ve seçim kutusunu kalan ilk kayda kaydırır (widget callback'i)."""
    db.gecmis_sil(int(kayit_id))
    st.session_state.pop(f"arsiv_sil_onay_{int(kayit_id)}", None)
    kalan = db.gecmis()
    if kalan.empty:
        st.session_state.pop("arsiv_kayit_sec", None)
    else:
        st.session_state["arsiv_kayit_sec"] = int(kalan["id"].iloc[0])
    st.toast("Denetim kaydı silindi.", icon=":material/delete:")


def sayfa_gecmis(ayar: dict | None = None) -> None:
    hero("Mükellef Arşivi", "Geçmiş denetim kayıtlarını inceleyin, bulguları indirin veya kaydı silin.")
    ustad_yonlendir("gecmis", ayar)

    g = db.gecmis()
    if g.empty:
        st.info(
            "Henüz kayıtlı denetim yok. Kurgan ajanı sekmesinde bir mizan denetleyip **Geçmişe kaydet** butonunu kullanın.",
            icon=":material/folder_open:",
        )
        return

    goster = _gecmis_goster(g)
    riskler = pd.to_numeric(goster["risk_skoru"], errors="coerce").dropna()
    bulgular = pd.to_numeric(goster["bulgu_sayisi"], errors="coerce").fillna(0)
    dolu_mukellefler = goster.loc[goster["mukellef"].str.strip() != "", "mukellef"]
    m = st.columns(4)
    metrik(m[0], len(goster), "Kayıtlı denetim")
    metrik(m[1], int(dolu_mukellefler.nunique()), "Mükellef")
    metrik(m[2], int(bulgular.sum()), "Bulgu sayısı")
    metrik(m[3], f"{(riskler.mean() if not riskler.empty else 0):.0f}/100", "Risk ortalaması")

    st.subheader("Denetim kayıtları", icon=":material/history:")
    st.dataframe(
        goster,
        width="stretch",
        hide_index=True,
        height=min(320, 40 + 35 * len(goster)),
        column_order=_GECMIS_SUTUN_SIRASI,
        column_config=_gecmis_sutun_ayari(),
        alt=(
            f"Mükellef arşivi: {len(goster)} kayıtlı denetimin mükellefi, dönemi, dosyası, "
            "risk skoru, bulgu sayısı ve kayıt zamanı."
        ),
    )

    st.subheader("Kayıt incele", icon=":material/find_in_page:")
    kayitlar = goster.set_index("id")
    secenekler = [int(i) for i in goster["id"].tolist()]

    def _kayit_etiketi(kayit_id: int) -> str:
        r = kayitlar.loc[kayit_id]
        donem = f" · {r['donem']}" if str(r["donem"]).strip() else ""
        return f"{r['mukellef'] or 'Adsız mükellef'}{donem} · {r['dosya_adi']} ({r['olusturma']})"

    secilen = st.selectbox(
        "İncelenecek denetim kaydını seçin",
        secenekler,
        format_func=_kayit_etiketi,
        key="arsiv_kayit_sec",
    )
    satir = kayitlar.loc[int(secilen)]
    risk_degeri = float(satir["risk_skoru"]) if pd.notna(satir["risk_skoru"]) else 0.0
    bulgu_sayisi = int(satir["bulgu_sayisi"]) if pd.notna(satir["bulgu_sayisi"]) else 0
    st.markdown(
        f"**{satir['mukellef'] or 'Adsız mükellef'}** · Dönem: {satir['donem'] or '—'} · "
        f"Dosya: {satir['dosya_adi'] or '—'} · Risk skoru: {risk_degeri:.1f}/100 · Bulgu: {bulgu_sayisi}"
    )

    detay = db.gecmis_detay(int(secilen))
    if detay.empty:
        st.caption("Bu kayıtta saklanmış bulgu satırı yok.")
    else:
        st.dataframe(
            detay,
            width="stretch",
            hide_index=True,
            height=min(420, 40 + 35 * len(detay)),
            alt=f"{satir['mukellef'] or 'Adsız mükellef'} denetimine ait {len(detay)} bulgu kaydı.",
        )
        st.download_button(
            "Bulgu tablosunu indir (CSV)",
            detay.to_csv(index=False, sep=";").encode("utf-8-sig"),
            f"Denetim_{int(secilen)}_Bulgulari.csv",
            "text/csv",
            icon=":material/download:",
        )

    with st.expander("Kaydı sil", icon=":material/delete_forever:"):
        st.caption("Bu işlem kaydı ve içindeki bulgu tablosunu kalıcı olarak siler.")
        onay = st.checkbox(
            "Seçili kaydı silmek istediğimi onaylıyorum",
            key=f"arsiv_sil_onay_{int(secilen)}",
        )
        if st.button(
            "Seçili kaydı sil",
            icon=":material/delete:",
            disabled=not onay,
            key=f"arsiv_sil_{int(secilen)}",
            on_click=_arsiv_sil_tiklandi,
            args=(int(secilen),),
        ):
            pass  # Silme işi ve sonraki seçimin ayarlanması callback içinde yapılır.


# ============================================================ yedek sayfa koruması
def __getattr__(name: str):
    """app.py'nin çağırdığı tanımsız sayfa fonksiyonları uygulamayı çökertmesin."""
    if name.startswith("sayfa_"):
        def _yedek_sayfa(ayar: dict | None = None, *args, **kwargs) -> None:
            ad = name.replace("sayfa_", "").replace("_", " ").capitalize()
            hero(ad, "Bu ekran henüz oluşturulmadı.")
            st.info(f"`{name}` fonksiyonu tanımlı değil. Diğer sekmeleri kullanabilirsiniz.", icon=":material/info:")
        _yedek_sayfa.__name__ = name
        return _yedek_sayfa
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
