"""Streamlit arayüzü: lüks kurumsal tema, 3B derinlikli bileşenler, ÜSTAD rehberi."""
from __future__ import annotations
import streamlit.components.v1 as components

from datetime import date

import pandas as pd
import streamlit as st

from . import analyzer, ayarlar, db, kurgan_motor, llm_client, ortak, rag
from . import luca_entegrasyon as luca
from . import surekli_ogrenme as ogren

RISK_ROZET = {"Kritik": "🔴 Kritik", "Yüksek": "🟠 Yüksek", "Orta": "🟡 Orta", "Düşük": "🟢 Düşük"}

CSS = """
<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
[data-testid="stToolbar"] {visibility: hidden;}
[data-testid="stDecoration"] {visibility: hidden;}

.stApp {
    background: radial-gradient(circle at 15% 10%, #13203a 0%, #0a1020 55%, #05070d 100%);
    background-attachment: fixed;
}

/* ---- HERO (derinlikli) ---- */
.hero {
    background: linear-gradient(135deg, #101b33 0%, #16254a 55%, #1d2f5c 100%);
    border: 1px solid rgba(212, 175, 55, 0.28);
    border-left: 5px solid #d4af37;
    color: #eef2f8;
    padding: 24px 30px;
    border-radius: 10px;
    margin-bottom: 20px;
    box-shadow: 0 18px 40px rgba(0,0,0,0.55), 0 3px 10px rgba(212,175,55,0.10), inset 0 1px 0 rgba(255,255,255,0.06);
}
.hero h1 {
    margin: 0;
    font-size: 1.65rem;
    font-weight: 700;
    letter-spacing: 0.6px;
    color: #f3e7c2;
    text-shadow: 0 2px 12px rgba(0,0,0,0.6);
}
.hero p {
    margin: 6px 0 0;
    color: #93a4c0;
    font-size: 0.94rem;
}

/* ---- ÜSTAD ---- */
.ustad-box {
    background: linear-gradient(135deg, #0e1a30 0%, #14254a 100%);
    border: 1px solid rgba(212,175,55,0.22);
    border-left: 4px solid #d4af37;
    border-radius: 10px;
    padding: 16px 22px;
    margin-bottom: 18px;
    color: #dbe4f2;
    box-shadow: 0 10px 26px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.05);
}
.ustad-title {
    font-weight: 700;
    font-size: 0.95rem;
    color: #e3c76a;
    letter-spacing: 0.5px;
    margin-bottom: 5px;
}
.ustad-text {
    font-size: 0.9rem;
    line-height: 1.55;
    color: #b6c4dc;
}

/* ---- KARTLAR (cam efekti, derinlik) ---- */
.kart {
    background: linear-gradient(160deg, rgba(22,37,74,0.85) 0%, rgba(14,26,48,0.9) 100%);
    border: 1px solid rgba(120,145,190,0.22);
    border-radius: 12px;
    padding: 18px 20px;
    height: 100%;
    backdrop-filter: blur(6px);
    box-shadow: 0 14px 30px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.06);
    transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease;
}
.kart:hover {
    transform: translateY(-4px);
    border-color: rgba(212,175,55,0.55);
    box-shadow: 0 22px 46px rgba(0,0,0,0.65), 0 0 20px rgba(212,175,55,0.18);
}
.kart h4 {
    margin: 0 0 6px;
    color: #f0d98a;
    font-weight: 700;
    font-size: 0.98rem;
    letter-spacing: 0.3px;
}
.kart p {
    margin: 0;
    color: #a9b8d0;
    font-size: 0.87rem;
    line-height: 1.5;
}

/* ---- METRİK ---- */
.metrik {
    background: linear-gradient(155deg, #12203a 0%, #0c1528 100%);
    border: 1px solid rgba(120,145,190,0.22);
    border-radius: 12px;
    padding: 16px 20px;
    color: #dbe4f2;
    box-shadow: 0 12px 28px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.05);
    transition: transform .25s ease, box-shadow .25s ease;
}
.metrik:hover {
    transform: translateY(-3px);
    box-shadow: 0 20px 40px rgba(0,0,0,0.65), 0 0 18px rgba(212,175,55,0.15);
}
.metrik .d {
    font-size: 1.85rem;
    font-weight: 800;
    color: #f0d98a;
    text-shadow: 0 2px 14px rgba(212,175,55,0.25);
    font-variant-numeric: tabular-nums;
}
.metrik .e {
    color: #8798b5;
    font-size: 0.8rem;
    letter-spacing: 0.4px;
    margin-top: 3px;
}

/* ---- KENAR ÇUBUĞU ---- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #081020 0%, #0d1a33 100%);
    border-right: 1px solid rgba(120,145,190,0.18);
    box-shadow: inset -1px 0 0 rgba(255,255,255,0.03);
}
[data-testid="stSidebar"] * { color: #c4d0e4 !important; }
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] [data-baseweb="select"] * {
    color: #eef2f8 !important;
    background: #0e1a30 !important;
    border-color: rgba(120,145,190,0.3) !important;
}

/* ---- SEKMELER (altın çizgili, lüks) ---- */
.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
    background: linear-gradient(135deg, rgba(16,27,51,0.9) 0%, rgba(14,26,48,0.9) 100%);
    padding: 12px 14px;
    border-radius: 14px;
    border: 1px solid rgba(120,145,190,0.18);
    box-shadow: 0 10px 24px rgba(0,0,0,0.45);
    flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
    height: auto !important;
    min-height: 48px !important;
    padding: 12px 20px !important;
    border-radius: 10px !important;
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid rgba(120,145,190,0.18) !important;
    color: #9fb0cd !important;
    font-size: 0.96rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.3px !important;
    transition: all 0.22s ease !important;
}
.stTabs [data-baseweb="tab"]:hover {
    background: rgba(212,175,55,0.10) !important;
    border-color: rgba(212,175,55,0.45) !important;
    color: #f0d98a !important;
    transform: translateY(-2px);
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #1d2f5c 0%, #24397a 100%) !important;
    color: #f3e7c2 !important;
    border: 1px solid rgba(212,175,55,0.65) !important;
    box-shadow: 0 8px 20px rgba(0,0,0,0.5), 0 0 16px rgba(212,175,55,0.2) !important;
    text-shadow: 0 1px 4px rgba(0,0,0,0.5) !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* ---- BUTONLAR ---- */
.stButton button {
    background: linear-gradient(135deg, #1a2a4d 0%, #223a6b 100%);
    color: #f0e6c8;
    border: 1px solid rgba(212,175,55,0.45);
    border-radius: 8px;
    font-weight: 600;
    font-size: 0.9rem;
    box-shadow: 0 6px 16px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.06);
    transition: all 0.2s ease;
}
.stButton button:hover {
    background: linear-gradient(135deg, #24397a 0%, #2f4a94 100%);
    border-color: #d4af37;
    color: #fff6d8;
    transform: translateY(-1px);
    box-shadow: 0 10px 22px rgba(0,0,0,0.55), 0 0 14px rgba(212,175,55,0.28);
}

/* ---- GENEL METİN ---- */
h1, h2, h3, h4, h5, h6 { color: #eef2f8 !important; }
p, li, .stMarkdown { color: #b6c4dc; }
.stCaption, caption { color: #7f92b0 !important; }
</style>
"""


def tema() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ============================================================ piyasa verileri
def _kur_bilgisi() -> dict:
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


def _altin_bilgisi(usd_try: float) -> float:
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

    usd_s = f"{usd_val:.4f} ₺" if usd_val > 0 else "—"
    eur_s = f"{eur_val:.4f} ₺" if eur_val > 0 else "—"
    gbp_s = f"{gbp_val:.4f} ₺" if gbp_val > 0 else "—"
    alt_s = f"{altin_val:.2f} ₺" if altin_val > 0 else "—"

    vitrin_html = f"""
    <style>
      @keyframes ışıkKayması {{
        0%   {{ background-position: -200% 50%; }}
        100% {{ background-position: 200% 50%; }}
      }}
      @keyframes nefes {{
        0%,100% {{ transform: translateZ(0) scale(1); }}
        50%     {{ transform: translateZ(12px) scale(1.015); }}
      }}
      @keyframes inceParlama {{
        0%,100% {{ box-shadow: 0 0 0 rgba(212,175,55,0.0), 0 18px 40px rgba(0,0,0,0.55); }}
        50%     {{ box-shadow: 0 0 26px rgba(212,175,55,0.35), 0 22px 46px rgba(0,0,0,0.65); }}
      }}
      body {{ margin:0; padding:0; background:transparent; font-family:'Inter','Segoe UI',sans-serif; }}
      .sahne {{
        perspective: 1100px;
      }}
      .vitrin {{
        position: relative;
        background: linear-gradient(135deg, #0d1730 0%, #16254a 45%, #1f3266 100%);
        border: 1px solid rgba(212,175,55,0.35);
        border-radius: 16px;
        padding: 24px 30px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 26px;
        color: #eef2f8;
        transform-style: preserve-3d;
        box-shadow: 0 18px 40px rgba(0,0,0,0.55), 0 3px 10px rgba(212,175,55,0.12), inset 0 1px 0 rgba(255,255,255,0.07);
        animation: inceParlama 6s ease-in-out infinite;
        overflow: hidden;
      }}
      .vitrin::before {{
        content: "";
        position: absolute; inset: 0;
        background: linear-gradient(110deg, transparent 30%, rgba(255,255,255,0.07) 45%, transparent 60%);
        background-size: 200% 100%;
        animation: ışıkKayması 7s linear infinite;
        pointer-events: none;
      }}
      .sol {{ display:flex; align-items:center; gap:20px; }}
      .amblem {{
        width: 70px; height: 70px;
        border-radius: 14px;
        background: linear-gradient(145deg, #1a2a52 0%, #0d1730 100%);
        border: 1.5px solid rgba(212,175,55,0.65);
        display: flex; align-items: center; justify-content: center;
        font-size: 26px; font-weight: 800; letter-spacing: 2px;
        color: #f0d98a;
        box-shadow: 0 10px 24px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08), 0 0 14px rgba(212,175,55,0.15);
        animation: nefes 5s ease-in-out infinite;
      }}
      .baslik-blok {{ }}
      .ust-etiket {{
        font-size: 10.5px; text-transform: uppercase; letter-spacing: 2.2px;
        color: #c9a94a; font-weight: 700; margin-bottom: 5px;
      }}
      .ana-baslik {{
        font-size: 23px; font-weight: 800; letter-spacing: 0.4px;
        color: #ffffff; line-height: 1.2;
        text-shadow: 0 2px 12px rgba(0,0,0,0.6);
      }}
      .alt-baslik {{
        font-size: 12.5px; color: #93a4c0; margin-top: 4px;
      }}
      .sag {{ text-align: right; }}
      .saat {{
        font-size: 30px; font-weight: 800; font-variant-numeric: tabular-nums;
        color: #f0d98a; letter-spacing: 1.5px; line-height: 1.05;
        text-shadow: 0 2px 14px rgba(212,175,55,0.3);
      }}
      .tarih {{ font-size: 11.5px; color: #93a4c0; margin-top: 4px; font-weight: 600; }}
      .kur-satir {{
        margin-top: 12px;
        display: flex; align-items: center; gap: 30px;
        background: linear-gradient(135deg, #0a1226 0%, #142042 100%);
        border: 1px solid rgba(212,175,55,0.28);
        border-radius: 12px;
        padding: 12px 20px;
        font-size: 12.5px;
        color: #b6c4dc;
        box-shadow: 0 10px 24px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.05);
      }}
      .kur-item {{ display:flex; align-items:baseline; gap:7px; }}
      .kur-ad {{ color: #8798b5; font-weight: 600; letter-spacing: 0.3px; }}
      .kur-deger {{ color: #f0d98a; font-weight: 800; font-variant-numeric: tabular-nums; font-size: 14px; }}
      .kur-zaman {{ margin-left: auto; color: #7f92b0; font-size: 11px; }}
    </style>

    <div class="sahne">
      <div class="vitrin">
        <div class="sol">
          <div class="amblem">VÖ</div>
          <div class="baslik-blok">
            <div class="ust-etiket">Mali Denetim Platformu</div>
            <div class="ana-baslik">Volkan Özdemir</div>
            <div class="alt-baslik">Tek Düzen Hesap Planı · E-Defter · Kurgan Denetim</div>
          </div>
        </div>
        <div class="sag">
          <div class="saat" id="canli-saat">--:--</div>
          <div class="tarih" id="canli-tarih">Yükleniyor</div>
        </div>
      </div>

      <div class="kur-satir">
        <div class="kur-item"><span class="kur-ad">USD/TRY</span><span class="kur-deger">{usd_s}</span></div>
        <div class="kur-item"><span class="kur-ad">EUR/TRY</span><span class="kur-deger">{eur_s}</span></div>
        <div class="kur-item"><span class="kur-ad">GBP/TRY</span><span class="kur-deger">{gbp_s}</span></div>
        <div class="kur-item"><span class="kur-ad">Gram Altın</span><span class="kur-deger">{alt_s}</span></div>
        <div class="kur-zaman" id="kur-zaman">—</div>
      </div>
    </div>

    <script>
      function saatGuncelle() {{
        const simdi = new Date();
        document.getElementById('canli-saat').textContent = simdi.toLocaleTimeString('tr-TR', {{ hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }});
        document.getElementById('canli-tarih').textContent = simdi.toLocaleDateString('tr-TR', {{
          day: '2-digit', month: 'long', year: 'numeric', weekday: 'long'
        }});
      }}
      saatGuncelle();
      setInterval(saatGuncelle, 1000);
      document.getElementById('kur-zaman').textContent = 'Son güncelleme: ' + new Date().toLocaleTimeString('tr-TR', {{ hour12: false, hour: '2-digit', minute: '2-digit' }});
    </script>
    """
    components.html(vitrin_html, height=195)


def hero(baslik: str, alt: str = "") -> None:
    st.markdown(f'<div class="hero"><h1>{baslik}</h1><p>{alt}</p></div>', unsafe_allow_html=True)


def metrik(sutun, deger, etiket) -> None:
    sutun.markdown(f'<div class="metrik"><div class="d">{deger}</div><div class="e">{etiket}</div></div>',
                   unsafe_allow_html=True)


def kart(sutun, baslik, metin) -> None:
    sutun.markdown(f'<div class="kart"><h4>{baslik}</h4><p>{metin}</p></div>', unsafe_allow_html=True)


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
    m = st.session_state.get("mizan")
    df = st.session_state.get("bulgu_df")
    fis_df = st.session_state.get("fis_df")
    yeni_h = st.session_state.get("yeni_hesaplar", {})
    bulgu_sayisi = len(df) if df is not None else 0

    if sayfa_kodu == "genel":
        if m is None:
            mesaj = (
                "Denetime başlamak için üstteki <b>Kurgan Motoru</b> sekmesine geçin ve Excel/CSV mizan dosyasını yükleyin. "
                "Tüm hesaplar 1'den 999'a kadar Tek Düzen Hesap Planı hiyerarşisine göre taranacaktır."
            )
        else:
            kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
            mesaj = (
                f"<b>{st.session_state.get('mizan_adi')}</b> mizanı açık. Toplam <b>{bulgu_sayisi}</b> bulgu "
                f"(<b>{kritik} Kritik</b>) tespit edildi. Düzeltme sonrası görünüm için <b>Mizan Hâkimi</b> sekmesine geçin."
            )

    elif sayfa_kodu == "kurgan":
        if m is None:
            mesaj = (
                "Mizan dosyanızı yükleyin ve <b>Denetimi Başlat</b> butonuna tıklayın. "
                "AI analizi için kenar çubuğunda API anahtarınızın kayıtlı olması gerekir."
            )
        else:
            kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
            yuksek = int((df["Risk Seviyesi"] == "Yüksek").sum()) if df is not None and not df.empty else 0
            mesaj = (
                f"Tarama tamamlandı. <b>{kritik} Kritik</b>, <b>{yuksek} Yüksek</b> riskli kalem tespit edildi. "
                f"Bulgu tablosunu gözden geçirin; değişiklikleri kalıcı kural olarak öğretebilirsiniz."
            )

    elif sayfa_kodu == "hakim":
        mesaj = (
            "Mizan kod hiyerarşisine göre renklendirildi. <b>Kırmızı ve turuncu satırlar</b> TDHP'ye aykırı kalemleri gösterir. "
            "Düzeltme sonrası borç/alacak/bakiye sütunlarından 191/391 KDV ve hazır değerlerin durumunu kontrol edin."
        )

    elif sayfa_kodu == "luca":
        if yeni_h and fis_df is None:
            mesaj = (
                "Önce <b>Luca_Hesap_Plani_Aktarimi.csv</b> dosyasını indirip Luca'ya aktarın. "
                "Ardından <b>Fişleri Oluştur</b> butonuna basarak mahsup fişlerini üretin."
            )
        elif fis_df is not None:
            mesaj = (
                f"Toplam <b>{fis_df['Fiş No'].nunique()} adet</b> mahsup fişi hazır. "
                f"<b>Luca_Fis_Aktarimi.xlsx</b> dosyasını indirip aktarabilirsiniz."
            )
        else:
            mesaj = (
                "Mükellef adı ve Vergi/TC numarasını kontrol edip <b>Fişleri Oluştur</b> butonuna basın. "
                "Açıklamalar vergi incelemesi ve Kurgan kriterlerine uyumlu hazırlanacaktır."
            )

    elif sayfa_kodu == "ogren":
        mesaj = (
            "Öğretilen kalıcı kurallar burada listelenir. Her kural sonraki denetimlerde otomatik uygulanır; "
            "hatalı olduğunu düşündüğünüz kuralı silebilirsiniz."
        )

    else:
        mesaj = "Size nasıl yardımcı olabilirim?"

    st.markdown(
        f'<div class="ustad-box">'
        f'<div class="ustad-title">ÜSTAD · Kıdemli YMM & Denetim Rehberi</div>'
        f'<div class="ustad-text">{mesaj}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    with st.expander("ÜSTAD'a Danış", expanded=False):
        st.session_state.setdefault("ustad_gecmis", [])
        for rol, icerik in st.session_state["ustad_gecmis"][-6:]:
            kim = "**Siz:**" if rol == "user" else "**ÜSTAD:**"
            st.markdown(f"{kim} {icerik}")

        c_soru, c_btn = st.columns([5, 1])
        soru = c_soru.text_input(
            "Sorunuzu yazın",
            placeholder="Örn: 108 kredi kartı alacak bakiyesini nasıl kapatmalıyız?",
            key=f"ustad_input_{sayfa_kodu}",
            label_visibility="collapsed",
        )
        if c_btn.button("Sor", key=f"ustad_btn_{sayfa_kodu}", width="stretch") and soru.strip():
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
    sb.markdown("### AI Ayarları")
    sb.selectbox("Sağlayıcı", list(ayarlar.SAGLAYICILAR), key="ayar_saglayici", on_change=_saglayici_degisti)
    sb.caption(ayarlar.SAGLAYICILAR[st.session_state["ayar_saglayici"]]["not"])
    sb.text_input("API Adresi", key="ayar_adres")
    sb.text_input("API Anahtarı", key="ayar_anahtar", type="password")
    sb.text_input("Model", key="ayar_model")
    sb.slider("Sıcaklık", 0.0, 1.0, key="ayar_sicaklik", step=0.05)
    sb.checkbox("AI desteğini kullan", key="ayar_ai")
    sb.number_input("Atıl kasa limiti (TL)", min_value=0.0, step=500.0, key="ayar_kasa")
    ayar = {"saglayici": st.session_state["ayar_saglayici"], "api_adresi": st.session_state["ayar_adres"],
            "api_anahtari": st.session_state["ayar_anahtar"], "model": st.session_state["ayar_model"],
            "sicaklik": st.session_state["ayar_sicaklik"], "ai_kullan": st.session_state["ayar_ai"],
            "kasa_limiti": st.session_state["ayar_kasa"]}
    c1, c2 = sb.columns(2)
    if c1.button("Kaydet", width="stretch"):
        ayarlar.kaydet(ayar)
        sb.success("Kaydedildi.")
    if c2.button("Test Et", width="stretch"):
        ok, mesaj = llm_client.baglanti_test(ayar)
        (sb.success if ok else sb.error)(mesaj)
    sb.markdown("---")
    sb.caption("ÜSTAD her ekranda mizan durumunu takip eder.")
    return ayar


# ============================================================ genel bakış
def sayfa_genel_bakis(ayar: dict | None = None) -> None:
    hoşgeldin()
    ustad_yonlendir("genel", ayar)

    s = db.sayaclar()
    c = st.columns(4)
    metrik(c[0], s.get("denetim", 0), "Tamamlanan Denetim")
    metrik(c[1], s.get("bulgu", 0), "Tespit Edilen Bulgu")
    metrik(c[2], s.get("kural", 0), "Öğrenilen Kural")
    metrik(c[3], s.get("mevzuat", 0), "Mevzuat Kaynağı")
    st.write("")

    m = st.session_state.get("mizan")
    df_aktif = st.session_state.get("bulgu_df")
    if m is not None and df_aktif is not None:
        rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(
            m, df_aktif, st.session_state.get("duzeltmeler", {}), st.session_state.get("yeni_hesaplar", {})
        )
        st.subheader(f"Aktif Mizan: {st.session_state.get('mizan_adi', '')}")
        a1, a2, a3, a4 = st.columns(4)
        metrik(a1, f"{kurgan_motor.risk_skoru(df_aktif):.0f}/100", "Kurgan Risk Skoru")
        metrik(a2, f"{rapor['duzeltilen_fis_sayisi']} Fiş", "Otomatik Mahsup")
        metrik(a3, f"{rapor['cari_oran']}", "Cari Oran")
        metrik(a4, f"{rapor['kaldirac']}", "Kaldıraç")
        st.write("")

        g_sol, g_sag = st.columns([3, 2])
        with g_sol:
            st.markdown("##### Hesap Gruplarına Göre Bulgu Dağılımı")
            if not df_aktif.empty:
                grup_adlari = {
                    "1": "1 Dönen Varlıklar", "2": "2 Duran Varlıklar",
                    "3": "3 Kısa Vadeli Borç", "4": "4 Uzun Vadeli Borç",
                    "5": "5 Özkaynaklar", "6": "6 Gelir Tablosu",
                    "7": "7 Maliyet Hesapları", "9": "9 Nazım Hesaplar",
                }
                g_seri = df_aktif["Hesap Kodu"].astype(str).str.strip().str[0].map(grup_adlari).fillna("Diğer")
                g_sayim = g_seri.value_counts().rename_axis("Hesap Grubu").reset_index(name="Bulgu")
                st.bar_chart(g_sayim.set_index("Hesap Grubu"), height=230, color="#d4af37")
            else:
                st.success("Riskli bulgu yok.")

        with g_sag:
            st.markdown("##### E-Defter & Banka Uygunluk")
            edef_durum = "Hazır" if rapor["edefter_uygun"] else "Manuel Kayıt Bekliyor"
            ozet = [
                f"Taranan Hesap: {rapor['toplam_hesap']} ({rapor['detay_hesap_sayisi']} muavin)",
                f"Kalan Ters Bakiye: {rapor['ters_kalan_sayisi']}",
                f"KDV & Maliyet Açığı: {rapor['kdv_kalan_sayisi'] + rapor['maliyet_kalan_sayisi']}",
                f"E-Defter Uygunluk: {edef_durum}",
            ]
            st.info("\n\n".join(ozet))

    st.subheader("2026 Mevzuat Hatırlatmaları")
    k = st.columns(4)
    kart(k[0], "Kasa & 131 Adat", "Dönem sonu atıl kasa ve ortak cari hesapları sıfırlanmalı, emsal faiz faturalandırılmalıdır.")
    kart(k[1], "Binek Oto %30 KKEG", "GVK md. 40 uyarınca yakıt, bakım ve amortisman giderlerinin %30'u 950/951 nazımda izlenmelidir.")
    kart(k[2], "Finansman Kısıtlaması", "Yabancı kaynağı özkaynağı aşan firmalarda 780 giderlerinin %10'u KKEG dikkate alınmalıdır.")
    kart(k[3], "E-Defter Berat Kontrolü", "191/391 KDV ve 6xx/7xx kapanış kayıtları tamamlanmadan GİB beratı oluşturulmamalıdır.")
    st.write("")

    st.subheader("Son Denetimler")
    g = db.gecmis().head(8)
    if g.empty:
        st.info("Henüz kayıtlı denetim yok. İlk denetim için **Kurgan Motoru** sekmesine geçin.")
    else:
        st.dataframe(g, width="stretch", hide_index=True)


# ============================================================ kurgan motoru
def _bulgu_goster(ayar):
    df = st.session_state["bulgu_df"]
    d = st.session_state["denge"]
    c = st.columns(5)
    metrik(c[0], len(df), "Toplam Bulgu")
    metrik(c[1], int((df["Risk Seviyesi"] == "Kritik").sum()), "Kritik")
    metrik(c[2], int((df["Risk Seviyesi"] == "Yüksek").sum()), "Yüksek")
    metrik(c[3], int((df["Risk Seviyesi"] == "Orta").sum()), "Orta")
    metrik(c[4], f"{kurgan_motor.risk_skoru(df):.0f}/100", "Risk Skoru")
    st.write("")
    if d["dengeli"]:
        st.success(f"Mizan dengeli. Borç/Alacak toplamı: {ortak.tr_bicim(d['borc'])} TL")
    else:
        st.error(f"Mizan DENGESİZ. Fark: {ortak.tr_bicim(d['fark'])} TL")
    for u in st.session_state["mizan_uyari"]:
        st.caption(u)
    for h in st.session_state.get("ai_hata", []):
        st.warning("AI uyarısı: " + h)

    rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(
        st.session_state["mizan"], df, st.session_state.get("duzeltmeler", {}), st.session_state.get("yeni_hesaplar", {})
    )
    st.markdown("#### Otonom TDHP Denetim Ajanı")
    a1, a2, a3, a4 = st.columns(4)
    kart(a1, "TDHP Tarama", f"{rapor['toplam_hesap']} hesap tarandı.")
    kart(a2, "Karşılık & Virman", f"{rapor['duzeltilen_fis_sayisi']} mahsup fişi oluşturuldu.")
    kart(a3, "1-999 Otokontrol", f"Ters bakiye: {rapor['ters_kalan_sayisi']} | KDV/Maliyet açık: {rapor['kdv_kalan_sayisi'] + rapor['maliyet_kalan_sayisi']}")
    kart(a4, "Nihai Uygunluk", f"Cari Oran: {rapor['cari_oran']} | Kaldıraç: {rapor['kaldirac']}")
    st.write("")
    eksik_listesi = rapor.get("fissiz_uyarilar", [])
    if rapor["edefter_uygun"] and rapor["banka_uygun"]:
        st.success("Mizan E-Defter ve bankaya gönderilmeye tam uygundur.")
    elif rapor["tdhp_uygun"] and not eksik_listesi:
        st.warning(f"E-Deftere uygun / Banka kredi riski: Kaldıraç Oranı ({rapor['kaldirac']}) yüksek.")
    elif rapor["tdhp_uygun"] and eksik_listesi:
        st.warning(f"TDHP hesapları kapatıldı ancak {len(eksik_listesi)} adet manuel kayıt eksik.")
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
            nedenler.append("Belge/kayıt bekleyen bulgular: " + " | ".join(eksikler[:5]))
        if rapor.get("kaldirac", 0) > 2.5:
            nedenler.append(f"Kaldıraç Oranı ({rapor['kaldirac']}) yüksek")
        st.warning("E-Defter / Banka onayı için tamamlanması gerekenler: " + " | ".join(nedenler))

    st.markdown("#### Bulgu Tablosu")
    st.caption("Alanları değiştirirseniz kalıcı kural olarak öğretebilirsiniz.")
    duz = st.data_editor(
        df, key="bulgu_editor", hide_index=True, width="stretch", num_rows="fixed",
        disabled=["Bulgu No", "Hesap Kodu", "Hesap Adı", "Kaynak"],
        column_config={"Risk Seviyesi": st.column_config.SelectboxColumn(options=kurgan_motor.RISKLER),
                       "Detay Açıklama": st.column_config.TextColumn(width="large"),
                       "Bulgu": st.column_config.TextColumn(width="large")})
    st.session_state["bulgu_df"] = duz
    degisen = ogren.degisiklikleri_bul(st.session_state["bulgu_orj"], duz, "Bulgu No", ogren.BULGU_ALANLARI)
    if degisen:
        st.success(f"{len(degisen)} alanda değişiklik algılandı.")
    if st.button("Değişiklikleri Kalıcı Kural Olarak Öğret", key="ogren_bulgu", disabled=not bool(degisen)):
        n = ogren.kaydet(degisen, "kurgan")
        st.session_state["bulgu_orj"] = duz.copy()
        st.success(f"{n} kural kaydedildi.")

    b1, b2 = st.columns(2)
    b1.download_button("CSV İndir", duz.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       "Kurgan_Denetim_Sonucu.csv", "text/csv", width="stretch")
    if b2.button("Geçmişe Kaydet", width="stretch"):
        db.gecmis_ekle(st.session_state.get("muk_ad") or "Adsız mükellef", st.session_state.get("muk_donem", ""),
                       st.session_state.get("mizan_adi", ""), kurgan_motor.risk_skoru(duz), duz)
        st.success("Denetim geçmişe kaydedildi.")


def sayfa_kurgan(ayar: dict) -> None:
    hero("Kurgan Motoru", "Mizan yükleyin; tüm hesaplar Tek Düzen Hesap Planı'na göre taranır.")
    ustad_yonlendir("kurgan", ayar)
    dosya = st.file_uploader("Mizan dosyası (Excel / CSV)", type=["xlsx", "xls", "xlsm", "csv"], key="mizan_dosya")
    ai_acik = st.checkbox("AI ile tam mizan okuma",
                          value=llm_client.hazir_mi(ayar), disabled=not llm_client.hazir_mi(ayar),
                          help="Kenar çubuğunda API anahtarı girili ve 'AI desteğini kullan' işaretli olmalıdır.")
    if st.button("Denetimi Başlat", type="primary", disabled=dosya is None):
        try:
            m = analyzer.mizan_oku(dosya.getvalue(), dosya.name)
        except Exception as e:
            st.error(f"Mizan okunamadı: {e}")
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
        st.info("Başlamak için mizan dosyası yükleyip Denetimi Başlat'a basın.")


# ============================================================ mizan hâkimi
def _mh_bakiye(m, kodlar, taraf="borc"):
    y = m.yapraklar
    alt = y[y["k3"].isin(kodlar) | y["k3"].apply(lambda k: any(k.startswith(x) for x in kodlar))]
    return float(alt["bakiye"].sum()) if taraf == "borc" else float(-alt["bakiye"].sum())


def sayfa_mizan_hakimi(ayar: dict) -> None:
    hero("Mizan Hâkimi", "Kod hiyerarşisi denetimi ve düzeltme sonrası mizan görünümü.")
    ustad_yonlendir("hakim", ayar)
    if st.session_state.get("mizan") is None:
        st.info("Önce Kurgan Motoru sekmesinde bir mizan denetleyin.")
        return

    m = st.session_state["mizan"]
    df_denetim = st.session_state.get("bulgu_df", pd.DataFrame())
    duzeltmeler = st.session_state.get("duzeltmeler", {})
    yeni_hesaplar = st.session_state.get("yeni_hesaplar", {})

    st.subheader("Canlı Mizan Denetimi")
    sim_df = kurgan_motor.mizan_hiyerarsi_ve_simulasyon(m, df_denetim, duzeltmeler, yeni_hesaplar)

    f1, f2, f3 = st.columns([2, 2, 2])
    filtre_durum = f1.multiselect(
        "Duruma göre filtrele",
        ["Kritik", "Yüksek", "Orta", "Düşük", "Yeni Hesap", "Uygun"],
        default=["Kritik", "Yüksek", "Orta", "Düşük", "Yeni Hesap", "Uygun"],
    )
    sadece_yaprak = f2.checkbox("Sadece Muavin / Detay Hesapları", value=False)
    arama = f3.text_input("Hesap Kodu / Adı Ara", placeholder="ör. 100, 120, KASA...")

    goster_df = sim_df[sim_df["Denetim Durumu"].isin(filtre_durum)].copy()
    if sadece_yaprak:
        goster_df = goster_df[goster_df["Seviye"] == "Muavin/Detay"]
    if arama.strip():
        q = arama.strip().lower()
        goster_df = goster_df[
            goster_df["Hesap Kodu"].str.lower().str.contains(q, na=False)
            | goster_df["Hesap Adı"].str.lower().str.contains(q, na=False)
        ]

    def _satir_renklendir(row):
        durum = row["Denetim Durumu"]
        renk_haritasi = {
            "Kritik": "background-color: #3a1a1a; color: #ffb0b0; font-weight: 600;",
            "Yüksek": "background-color: #3a2a15; color: #ffd0a0; font-weight: 500;",
            "Orta": "background-color: #333015; color: #f0e080;",
            "Düşük": "background-color: #152a3a; color: #a0c8f0;",
            "Yeni Hesap": "background-color: #153a20; color: #a0e0b0; font-weight: 600;",
        }
        stil = renk_haritasi.get(durum, "")
        if row["Seviye"] in ("Ana Grup", "Ana Hesap") and not stil:
            stil = "background-color: #16254a; font-weight: 600;"
        return [stil] * len(row)

    st.caption("Kırmızı: Kritik TDHP aykırılığı · Turuncu: Yüksek risk · Sarı: Orta risk · Yeşil: Yeni hesap")
    st.dataframe(
        goster_df.style.apply(_satir_renklendir, axis=1).format({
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
    )

    st.download_button(
        "Öncesi / Sonrası Mizanı İndir (CSV)",
        sim_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "Duzeltme_Sonrasi_Mizan_Karsilastirma.csv",
        "text/csv",
    )

    st.markdown("---")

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
        "UYGUN": "background-color:#153a20;color:#a0e0b0;font-weight:600;",
        "RİSKLİ": "background-color:#333015;color:#f0e080;font-weight:500;",
        "KRİTİK": "background-color:#3a1a1a;color:#ffb0b0;font-weight:600;",
        "HESAPLANAMADI": "background-color:#16254a;color:#7f92b0;",
    }

    def _oran_renk(row):
        return [oran_renk.get(row["Durum"], "")] * len(row)

    st.markdown("#### Düzeltme Sonrası Finansal Oranlar")
    st.dataframe(
        oran_df.style.apply(_oran_renk, axis=1).format(
            {"Değer": "{:,.2f}", "Eşik": "{:,.2f}"}, na_rep="-"),
        width="stretch",
        hide_index=True,
    )
    st.download_button(
        "Finansal Oranları İndir (CSV)",
        oran_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "Finansal_Oranlar.csv",
        "text/csv",
        width="stretch",
    )

    eksik_oranlar = oran_df[oran_df["Durum"] != "UYGUN"]
    if eksik_oranlar.empty:
        st.success("Tüm finansal oranlar eşik değerlerini karşılıyor.")
    else:
        st.warning("Eşiği karşılamayan oranlar: " + " | ".join(f"{r['Oran']} ({r['Durum']})" for _, r in eksik_oranlar.iterrows()))

    st.markdown("#### Denetim Ajanı Uygunluk Özeti")
    o1, o2, o3, o4 = st.columns(4)
    kart(o1, "TDHP Uygunluk", "Tam" if rapor.get("tdhp_uygun") else "Eksik kayıt var")
    kart(o2, "E-Defter Uygunluk", "Hazır" if rapor.get("edefter_uygun") else "Manuel kayıt bekliyor")
    kart(o3, "Banka Uygunluk", "Uygun" if rapor.get("banka_uygun") else "Kaldıraç/cari oran sınırda")
    kart(o4, "Otomatik Mahsup", f"{rapor.get('duzeltilen_fis_sayisi', 0)} fiş")


# ============================================================ luca entegrasyonu
def _fis_uretici_bul():
    for mod in (luca, kurgan_motor):
        for ad in ("fisleri_olustur", "fis_olustur", "mahsup_fisleri_olustur", "fisleri_hazirla", "fis_uret"):
            fn = getattr(mod, ad, None)
            if callable(fn):
                return fn
    return None


def sayfa_luca(ayar: dict | None = None) -> None:
    hero("Luca Entegrasyonu", "Hesap planı aktarımı ve mahsup fişleri.")
    ustad_yonlendir("luca", ayar)
    if st.session_state.get("mizan") is None:
        st.info("Önce Kurgan Motoru sekmesinde bir mizan denetleyin.")
        return

    yeni_h = st.session_state.get("yeni_hesaplar", {}) or {}

    st.markdown("### 1. Luca Hesap Planı Aktarımı")
    if yeni_h:
        hp_df = pd.DataFrame(
            [{"Hesap Kodu": str(k), "Hesap Adı": str(v)}
             for k, v in sorted(yeni_h.items(), key=lambda kv: str(kv[0]))]
        )
        st.dataframe(hp_df, width="stretch", hide_index=True)
        st.download_button(
            "Luca_Hesap_Plani_Aktarimi.csv",
            hp_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
            "Luca_Hesap_Plani_Aktarimi.csv", "text/csv", width="stretch")
    else:
        st.info("Düzeltme için açılması gereken yeni hesap yok.")

    st.markdown("### 2. Mahsup Fişleri")
    st.session_state.setdefault("muk_ad", "")
    st.session_state.setdefault("muk_vkn", "")
    st.session_state.setdefault("muk_donem", "")
    m1, m2, m3 = st.columns([2, 2, 1])
    m1.text_input("Mükellef Adı / Ünvanı", key="muk_ad")
    m2.text_input("Vergi / TC Kimlik No", key="muk_vkn")
    m3.text_input("Dönem", key="muk_donem", placeholder="2026")

    if st.button("Fişleri Oluştur", type="primary", width="stretch"):
        uretici = _fis_uretici_bul()
        if uretici is None:
            st.error("Fiş üretme fonksiyonu bulunamadı.")
        else:
            with st.spinner("Mahsup fişleri hazırlanıyor..."):
                sonuc = None
                for deneme in (
                    lambda: uretici(st.session_state["mizan"], st.session_state.get("duzeltmeler", {}),
                                    st.session_state.get("yeni_hesaplar", {})),
                    lambda: uretici(st.session_state["mizan"]),
                    lambda: uretici(),
                ):
                    try:
                        sonuc = deneme()
                        break
                    except TypeError:
                        continue
                    except Exception as e:
                        st.error(f"Fiş üretilirken hata: {e}")
                        sonuc = None
                        break
            if isinstance(sonuc, pd.DataFrame):
                st.session_state["fis_df"] = sonuc
                st.session_state["fis_orj"] = sonuc.copy()
            elif isinstance(sonuc, (list, tuple)):
                df = pd.DataFrame(list(sonuc))
                st.session_state["fis_df"] = df
                st.session_state["fis_orj"] = df.copy()
            elif sonuc is not None:
                st.warning("Fiş üretici tablo döndürmedi.")

    fis_df = st.session_state.get("fis_df")
    if fis_df is not None and not fis_df.empty:
        fis_sayisi = fis_df["Fiş No"].nunique() if "Fiş No" in fis_df.columns else len(fis_df)
        st.markdown(f"**{fis_sayisi} adet mahsup fişi hazır.**")
        st.dataframe(fis_df, width="stretch", hide_index=True, height=380)
        b1, b2 = st.columns(2)
        b1.download_button("Luca_Fis_Aktarimi.csv",
                           fis_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           "Luca_Fis_Aktarimi.csv", "text/csv", width="stretch")
        try:
            from io import BytesIO
            tampon = BytesIO()
            fis_df.to_excel(tampon, index=False)
            b2.download_button("Luca_Fis_Aktarimi.xlsx", tampon.getvalue(),
                               "Luca_Fis_Aktarimi.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               width="stretch")
        except Exception as e:
            b2.caption(f"Excel üretilemedi ({e}); CSV kullanın.")


# ============================================================ sürekli öğrenme
def sayfa_ogrenme(ayar: dict | None = None) -> None:
    hero("Sürekli Öğrenme", "Öğretilen kalıcı kurallar ve AI prompt hafızası.")
    ustad_yonlendir("ogren", ayar)

    try:
        s = db.sayaclar()
    except Exception:
        s = {}
    m1, m2, m3 = st.columns(3)
    metrik(m1, s.get("kural", 0), "Kalıcı Kural")
    metrik(m2, s.get("bulgu", 0), "Toplam Bulgu")
    metrik(m3, s.get("mevzuat", 0), "Mevzuat Kaynağı")
    st.write("")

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

    st.markdown("#### Öğrenilen Kalıcı Kurallar")
    if not goster_df.empty:
        st.dataframe(goster_df, width="stretch", hide_index=True, height=300)
    else:
        st.info("Henüz kayıtlı kural yok. Kurgan Motoru sekmesinde bulgu tablosunu düzenleyip kalıcı kural olarak öğretebilirsiniz.")

    st.markdown("#### AI Prompt Hafızası")
    try:
        metin = (ogren.prompt_metni() or "").strip()
    except Exception as e:
        metin = ""
        st.warning(f"Prompt hafızası okunamadı: {e}")
    if metin:
        st.code(metin, language="markdown")
        st.download_button("Kural Hafızasını İndir (TXT)", metin.encode("utf-8-sig"),
                           "Ogrenilmis_Kurallar.txt", "text/plain", width="stretch")
    else:
        st.caption("Prompt hafızası boş.")

    st.markdown("#### Yönetim")
    y1, y2 = st.columns(2)
    if y1.button("Listeyi Yenile", width="stretch"):
        st.rerun()
    silici = None
    for ad in ("kurallari_sifirla", "kurallari_sil", "sifirla", "temizle"):
        fn = getattr(ogren, ad, None)
        if callable(fn):
            silici = fn
            break
    if silici is not None:
        if y2.button("Tüm Kuralları Sil", width="stretch", type="secondary"):
            try:
                silici()
                st.success("Kural hafızası temizlendi.")
                st.rerun()
            except Exception as e:
                st.error(f"Silinemedi: {e}")
    else:
        y2.caption("Toplu silme desteği tanımlı değil.")


# ============================================================ yedek sayfa koruması
def __getattr__(name: str):
    if name.startswith("sayfa_"):
        def _yedek_sayfa(ayar: dict | None = None, *args, **kwargs) -> None:
            ad = name.replace("sayfa_", "").replace("_", " ").title()
            hero(ad, "Bu ekran henüz yeniden oluşturulmadı.")
            st.info(f"`{name}` fonksiyonu tanımlı değil. Diğer sekmeleri kullanabilirsiniz.")
        _yedek_sayfa.__name__ = name
        return _yedek_sayfa
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
