"""Streamlit arayüzü: tema, bileşenler, ÜSTAD denetmen rehberi ve ekranlar."""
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
.hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 45%, #6d28d9 85%, #db2777 100%);
    color: #fff;
    padding: 28px 34px;
    border-radius: 22px;
    margin-bottom: 20px;
    box-shadow: 0 18px 36px rgba(15, 23, 42, 0.45), 0 6px 14px rgba(109, 40, 217, 0.35), inset 0 1px 0 rgba(255,255,255,0.22);
}
.hero h1 {
    margin: 0;
    font-size: 2.0rem;
    letter-spacing: 1.5px;
    color: #fff;
    text-shadow: 0 2px 8px rgba(0,0,0,0.45), 0 0 18px rgba(96,165,250,0.55);
}
.hero p { margin: 8px 0 0; opacity: 0.92; font-size: 1.02rem; }

.welcome {
    text-align: center;
    padding: 24px 20px;
    margin-bottom: 18px;
    border-radius: 20px;
    background: linear-gradient(135deg, #111827, #1e1b4b, #312e81);
    box-shadow: 0 16px 34px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.15);
}
.welcome h2 {
    font-size: 1.65rem;
    letter-spacing: 2.5px;
    margin: 0;
    color: #f8fafc;
    text-shadow: 0 0 10px rgba(59,130,246,0.75), 0 0 22px rgba(168,85,247,0.55);
}

.ustad-box {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #1e1b4b 100%);
    border-left: 6px solid #f59e0b;
    border-radius: 16px;
    padding: 16px 22px;
    margin-bottom: 18px;
    color: #f8fafc;
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.35);
}
.ustad-title {
    font-weight: 800;
    font-size: 1.05rem;
    color: #fbbf24;
    letter-spacing: 0.8px;
    margin-bottom: 6px;
}
.ustad-text {
    font-size: 0.95rem;
    line-height: 1.55;
    color: #e2e8f0;
}

.kart {
    background: linear-gradient(145deg, #ffffff, #eef2ff);
    border: 1px solid #c7d2fe;
    border-radius: 18px;
    padding: 18px 20px;
    height: 100%;
    box-shadow: 0 10px 22px rgba(30, 58, 138, 0.16), 0 2px 6px rgba(0,0,0,0.08), inset 0 1px 0 rgba(255,255,255,0.9);
    transition: transform .25s ease, box-shadow .25s ease;
}
.kart:hover {
    transform: translateY(-4px);
    box-shadow: 0 20px 36px rgba(30, 58, 138, 0.30), 0 6px 12px rgba(109, 40, 217, 0.20);
}
.kart h4 { margin: 0 0 6px; color: #1e3a8a; font-weight: 700; }
.kart p { margin: 0; color: #475569; font-size: .93rem; }

.metrik {
    background: linear-gradient(145deg, #0f172a, #1e293b 55%, #312e81);
    border-radius: 18px;
    padding: 15px 19px;
    border: 1px solid rgba(148,163,184,0.35);
    color: #e2e8f0;
    box-shadow: 0 12px 26px rgba(2, 6, 23, 0.50), 0 0 14px rgba(59,130,246,0.20), inset 0 1px 0 rgba(255,255,255,0.14);
    transition: transform .25s ease, box-shadow .25s ease;
}
.metrik:hover {
    transform: translateY(-3px);
    box-shadow: 0 20px 36px rgba(2, 6, 23, 0.65), 0 0 22px rgba(168,85,247,0.45);
}
.metrik .d {
    font-size: 1.85rem;
    font-weight: 800;
    color: #7dd3fc;
    text-shadow: 0 0 12px rgba(125,211,252,0.55);
}
.metrik .e { color: #cbd5e1; font-size: .85rem; letter-spacing: .5px; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #020617, #0f172a 40%, #1e1b4b);
    box-shadow: inset -1px 0 0 rgba(255,255,255,0.06);
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #0f172a !important; }

.stTabs [data-baseweb="tab"] { font-weight: 700; letter-spacing: .4px; }
.stTabs [aria-selected="true"] { color: #6d28d9 !important; text-shadow: 0 0 8px rgba(109,40,217,0.35); }

/* BUYUK GORSEL SEKME TASARIMI */
.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
    padding: 14px 16px;
    border-radius: 20px;
    box-shadow: 0 14px 30px rgba(15, 23, 42, 0.45);
    flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
    height: auto !important;
    min-height: 64px !important;
    padding: 14px 22px !important;
    border-radius: 14px !important;
    background: rgba(255, 255, 255, 0.07) !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    color: #e2e8f0 !important;
    font-size: 1.08rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.5px !important;
    transition: all 0.25s ease !important;
}
.stTabs [data-baseweb="tab"]:hover {
    background: rgba(99, 102, 241, 0.28) !important;
    border-color: #818cf8 !important;
    transform: translateY(-2px);
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #2563eb 0%, #7c3aed 60%, #db2777 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.5) !important;
    box-shadow: 0 10px 24px rgba(124, 58, 237, 0.55) !important;
    text-shadow: 0 2px 6px rgba(0, 0, 0, 0.35) !important;
}
.stTabs [data-baseweb="tab-highlight"] {
    display: none !important;
}
</style>

"""


def tema() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ============================================================ piyasa verileri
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
    import json as _json

    kur = _kur_bilgisi()
    usd_val, eur_val, gbp_val = kur["usd"], kur["eur"], kur["gbp"]
    altin_val = _altin_bilgisi(usd_val)

    usd_s = f"{usd_val:.4f} ₺" if usd_val > 0 else "Veri alınamadı"
    eur_s = f"{eur_val:.4f} ₺" if eur_val > 0 else "-"
    gbp_s = f"{gbp_val:.4f} ₺" if gbp_val > 0 else "-"
    alt_s = f"{altin_val:.2f} ₺" if altin_val > 0 else "-"

    vitrin_html = f"""
    <style>
      @keyframes dalga {{
        0%   {{ transform: perspective(420px) rotateY(-7deg) skewY(0deg); }}
        25%  {{ transform: perspective(420px) rotateY(5deg)  skewY(1.8deg); }}
        50%  {{ transform: perspective(420px) rotateY(9deg)  skewY(0deg); }}
        75%  {{ transform: perspective(420px) rotateY(-3deg) skewY(-1.8deg); }}
        100% {{ transform: perspective(420px) rotateY(-7deg) skewY(0deg); }}
      }}
      @keyframes isik {{
        0%   {{ background-position: 0% 50%; }}
        50%  {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
      }}
      @keyframes nabiz {{ 0%,100%{{opacity:1;}} 50%{{opacity:0.25;}} }}
      body {{ margin:0; padding:0; background:transparent; font-family:'Segoe UI',sans-serif; }}
      .vitrin-kutu {{
        background: linear-gradient(125deg, #090d16 0%, #1e1b4b 48%, #3b0764 100%);
        border: 1px solid rgba(255,255,255,0.18);
        border-radius: 22px;
        padding: 18px 26px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 18px;
        box-shadow: 0 18px 36px rgba(9, 13, 22, 0.45);
        color: #fff;
      }}
      .bayrak-blok {{ display:flex; align-items:center; gap:16px; }}
      .bayrak-sarici {{
        position: relative; width: 108px; height: 70px; border-radius: 8px; overflow: hidden;
        box-shadow: 0 10px 22px rgba(0,0,0,0.6); animation: dalga 3.2s ease-in-out infinite;
        border: 1px solid rgba(255,255,255,0.28);
      }}
      .bayrak-sarici.osmanli {{ animation-delay: 0.7s; }}
      .dalga-golge {{
        position: absolute; inset: 0;
        background: linear-gradient(110deg, rgba(255,255,255,0) 15%, rgba(255,255,255,0.25) 32%, rgba(0,0,0,0.3) 50%, rgba(255,255,255,0.2) 68%, rgba(0,0,0,0.15) 85%);
        background-size: 200% 100%; animation: isik 3.2s ease-in-out infinite; pointer-events: none;
      }}
      .bayrak-etiket {{ text-align:center; font-size:10px; font-weight:800; color:#cbd5e1; margin-top:5px; letter-spacing:0.6px; }}
      .orta-mesaj {{ text-align:center; flex:1; }}
      .orta-ust {{ font-size:11.5px; text-transform:uppercase; letter-spacing:2px; color:#fbbf24; font-weight:800; margin-bottom:4px; }}
      .orta-baslik {{ font-size:24px; font-weight:900; letter-spacing:0.5px; color:#ffffff; text-shadow:0 2px 10px rgba(0,0,0,0.4); }}
      .orta-alt {{ font-size:12.5px; color:#cbd5e1; margin-top:4px; }}
      .saat-kutu {{
        background: rgba(15, 23, 42, 0.78); border: 1px solid rgba(251, 191, 36, 0.45);
        border-radius: 16px; padding: 11px 20px; text-align: right; min-width: 195px;
      }}
      .saat-rakam {{ font-size: 32px; font-weight: 900; font-variant-numeric: tabular-nums; letter-spacing: 1.5px; color: #fbbf24; line-height: 1.1; }}
      .tarih-yazi {{ font-size: 12px; color: #e2e8f0; margin-top: 4px; font-weight: 600; }}
      .kur-bar {{
        margin-top: 10px;
        display:flex; align-items:center; justify-content:space-between; gap:8px;
        background: linear-gradient(135deg, #090d16 0%, #172033 100%);
        border: 1px solid rgba(251,191,36,0.38);
        border-radius: 16px; padding: 10px 16px; color: #f8fafc;
      }}
      .kur-item {{ text-align:center; flex:1; border-right:1px solid rgba(255,255,255,0.12); }}
      .kur-item:last-child {{ border-right:none; }}
      .kur-ad {{ font-size:11px; color:#94a3b8; font-weight:700; letter-spacing:0.5px; }}
      .kur-deger {{ font-size:18px; font-weight:900; color:#fbbf24; margin-top:2px; font-variant-numeric:tabular-nums; }}
      .canli-durum {{ font-size:10px; color:#4ade80; font-weight:700; margin-top:2px; }}
      .nokta {{ display:inline-block; width:7px; height:7px; border-radius:50%; background:#4ade80; margin-right:4px; animation:nabiz 1.2s infinite; }}
    </style>

    <div class="vitrin-kutu">
      <div class="bayrak-blok">
        <div>
          <div class="bayrak-sarici">
            <svg viewBox="0 0 1200 800" width="100%" height="100%" preserveAspectRatio="none">
              <rect width="1200" height="800" fill="#E30A17"/>
              <circle cx="425" cy="400" r="200" fill="#ffffff"/>
              <circle cx="475" cy="400" r="160" fill="#E30A17"/>
              <polygon fill="#ffffff" points="583,400 764,458 652,305 652,495 764,342"/>
            </svg>
            <div class="dalga-golge"></div>
          </div>
          <div class="bayrak-etiket">TÜRKİYE CUMHURİYETİ</div>
        </div>
        <div>
          <div class="bayrak-sarici osmanli">
            <svg viewBox="0 0 1200 800" width="100%" height="100%" preserveAspectRatio="none">
              <rect width="1200" height="800" fill="#991B1B"/>
              <rect x="24" y="24" width="1152" height="752" fill="none" stroke="#FBBF24" stroke-width="14"/>
              <circle cx="430" cy="270" r="115" fill="#FBBF24"/>
              <circle cx="465" cy="270" r="92" fill="#991B1B"/>
              <circle cx="430" cy="530" r="115" fill="#FBBF24"/>
              <circle cx="465" cy="530" r="92" fill="#991B1B"/>
              <circle cx="720" cy="400" r="135" fill="#FBBF24"/>
              <circle cx="760" cy="400" r="108" fill="#991B1B"/>
            </svg>
            <div class="dalga-golge"></div>
          </div>
          <div class="bayrak-etiket">DEVLET-İ ALİYYE</div>
        </div>
      </div>

      <div class="orta-mesaj">
        <div class="orta-ust">KURGAN &amp; TDHP YAPAY ZEKA DENETİM MERKEZİ</div>
        <div class="orta-baslik">HOŞ GELDİNİZ ÜSTADIM VOLKAN ÖZDEMİR</div>
        <div class="orta-alt">Tek Düzen Hesap Planı, E-Defter Berat ve Mali Denetim Komuta Platformu</div>
      </div>

      <div class="saat-kutu">
        <div class="saat-rakam" id="canli-saat">--:--:--</div>
        <div class="tarih-yazi" id="canli-tarih">Yükleniyor...</div>
      </div>
    </div>

    <div class="kur-bar">
      <div class="kur-item">
        <div class="kur-ad">💵 USD / TRY</div>
        <div class="kur-deger" id="k-usd">{usd_s}</div>
        <div class="canli-durum"><span class="nokta"></span><span id="k-saat">CANLI AKIŞ</span></div>
      </div>
      <div class="kur-item">
        <div class="kur-ad">💶 EUR / TRY</div>
        <div class="kur-deger" id="k-eur">{eur_s}</div>
        <div class="canli-durum">ANLIK PİYASA</div>
      </div>
      <div class="kur-item">
        <div class="kur-ad">💷 GBP / TRY</div>
        <div class="kur-deger" id="k-gbp">{gbp_s}</div>
        <div class="canli-durum">ANLIK PİYASA</div>
      </div>
      <div class="kur-item">
        <div class="kur-ad">🪙 GRAM ALTIN</div>
        <div class="kur-deger" id="k-altin">{alt_s}</div>
        <div class="canli-durum">24 AYAR TRY</div>
      </div>
    </div>

    <script>
      function saatGuncelle() {{
        const simdi = new Date();
        document.getElementById('canli-saat').textContent = simdi.toLocaleTimeString('tr-TR', {{ hour12: false }});
        document.getElementById('canli-tarih').textContent = simdi.toLocaleDateString('tr-TR', {{
          day: '2-digit', month: 'long', year: 'numeric', weekday: 'long'
        }});
      }}
      saatGuncelle();
      setInterval(saatGuncelle, 1000);

      async function altinAl(usd) {{
        const kaynaklar = ['https://api.genelpara.com/embed/altin.json', 'https://gold-api.com'];
        for (const u of kaynaklar) {{
          try {{
            const r = await fetch(u + (u.indexOf('?') >= 0 ? '&' : '?') + 't=' + Date.now(), {{ cache: 'no-store' }});
            const d = await r.json();
            if (u.indexOf('genelpara') >= 0) {{
              const kayit = d && (d.GA || d['gram-altin']);
              const ham = kayit && (kayit.alis || kayit.satis || kayit.price);
              const fiyat = parseFloat(String(ham).replace(',', '.'));
              if (fiyat > 0) {{ document.getElementById('k-altin').textContent = fiyat.toFixed(2) + ' ₺'; return; }}
            }} else if (d && d.price) {{
              document.getElementById('k-altin').textContent = ((d.price / 31.1034768) * usd).toFixed(2) + ' ₺';
              return;
            }}
          }} catch (e) {{}}
        }}
      }}

      async function kurAl() {{
        const kaynaklar = [
          'https://open.er-api.com/v6/latest/USD',
          'https://er-api.com',
          'https://api.frankfurter.app/latest?from=USD&to=TRY,EUR,GBP'
        ];
        for (const u of kaynaklar) {{
          try {{
            const r = await fetch(u + (u.indexOf('?') >= 0 ? '&' : '?') + 't=' + Date.now(), {{ cache: 'no-store' }});
            const d = await r.json();
            const rt = d && d.rates;
            if (rt && rt.TRY) {{
              const usd = rt.TRY;
              document.getElementById('k-usd').textContent = usd.toFixed(4) + ' ₺';
              if (rt.EUR) document.getElementById('k-eur').textContent = (usd / rt.EUR).toFixed(4) + ' ₺';
              if (rt.GBP) document.getElementById('k-gbp').textContent = (usd / rt.GBP).toFixed(4) + ' ₺';
              document.getElementById('k-saat').textContent = new Date().toLocaleTimeString('tr-TR', {{ hour12: false }});
              altinAl(usd);
              return;
            }}
          }} catch (e) {{}}
        }}
      }}

      kurAl();
      setInterval(kurAl, 30000);
    </script>
    """
    components.html(vitrin_html, height=225)

    # ---------- Canlı radyo (HLS destekli gerçek yayın oynatıcısı) ----------
    # Not: TRT yayın adresleri zamanla değişebilir; değişirse aşağıdaki
    # sözlükteki URL'leri güncellemeniz yeterlidir.
    radyolar = {
        "📻 TRT FM (Canlı Yayın)": "https://radio-trtcanlifm.live.trt.com.tr/master_720.m3u8",
        "📻 TRT Radyo 1 (Haber)": "https://radio-trtradyo1.live.trt.com.tr/master_720.m3u8",
        "🎶 TRT Nağme (TSM)": "https://radio-trtnagme.live.trt.com.tr/master_720.m3u8",
        "🎵 TRT Türkü (THM)": "https://radio-trtturku.live.trt.com.tr/master_720.m3u8",
        "📰 TRT Haber Radyo": "https://radio-trthaber.live.trt.com.tr/master_720.m3u8",
    }
    rc1, rc2 = st.columns([1.2, 2.8])
    with rc1:
        sec_radyo = st.selectbox("Canlı Radyo", list(radyolar.keys()),
                                 label_visibility="collapsed", key="canli_radyo_sec")
    sec_url = radyolar[sec_radyo]

    radyo_html = """
    <style>
      body { margin:0; padding:0; background:transparent; font-family:'Segoe UI',sans-serif; }
      .rp {
        background: linear-gradient(135deg, #0b1220 0%, #1e1b4b 100%);
        border: 1px solid rgba(251,191,36,0.35);
        border-radius: 16px; padding: 12px 18px; color: #e2e8f0;
      }
      .rp-ust { display:flex; align-items:center; gap:8px; font-size:13px; font-weight:800; letter-spacing:.5px; }
      .rp-nokta { width:9px; height:9px; border-radius:50%; background:#4ade80; display:inline-block;
                  box-shadow:0 0 10px #4ade80; animation: rpNabiz 1.2s infinite; }
      @keyframes rpNabiz { 0%,100% { opacity:1; } 50% { opacity:.25; } }
      audio { width:100%; margin-top:10px; height:34px; }
      .rp-durum { font-size:11px; color:#94a3b8; margin-top:6px; }
    </style>
    <div class="rp">
      <div class="rp-ust"><span class="rp-nokta"></span>__STATION__</div>
      <audio id="rp-audio" controls autoplay></audio>
      <div id="rp-durum" class="rp-durum">Yayına baglaniyor...</div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/hls.js@1.5.13/dist/hls.min.js"></script>
    <script>
      var kaynak = __URL__;
      var audio = document.getElementById('rp-audio');
      var durum = document.getElementById('rp-durum');
      function bagla(src) {
        if (window.Hls && window.Hls.isSupported()) {
          var hls = new window.Hls({ maxBufferLength: 12 });
          hls.loadSource(src);
          hls.attachMedia(audio);
          hls.on(window.Hls.Events.MANIFEST_PARSED, function () {
            audio.play().catch(function () {});
            durum.textContent = 'Yayin acik — iyi dinlemeler.';
          });
          hls.on(window.Hls.Events.ERROR, function (ev, data) {
            if (data && data.fatal) {
              durum.textContent = 'Yayin alinamadi; asagidaki adresi yeni sekmede acabilirsiniz.';
            }
          });
        } else if (audio.canPlayType('application/vnd.apple.mpegurl')) {
          audio.src = src;
          audio.play().catch(function () {});
          durum.textContent = 'Yayin acik — iyi dinlemeler.';
        } else {
          durum.textContent = 'Tarayiciniz HLS yayinini desteklemiyor.';
        }
      }
      bagla(kaynak);
    </script>
    """.replace("__STATION__", sec_radyo).replace("__URL__", _json.dumps(sec_url))

    with rc2:
        components.html(radyo_html, height=140)
    st.caption(f"Yayın adresi (gerekirse yeni sekmede açın): {sec_url}")


def hero(baslik: str, alt: str = "") -> None:
    st.markdown(f'<div class="hero"><h1>{baslik}</h1><p>{alt}</p></div>', unsafe_allow_html=True)


def metrik(sutun, deger, etiket) -> None:
    sutun.markdown(f'<div class="metrik"><div class="d">{deger}</div><div class="e">{etiket}</div></div>',
                   unsafe_allow_html=True)


def kart(sutun, baslik, metin) -> None:
    sutun.markdown(f'<div class="kart"><h4>{baslik}</h4><p>{metin}</p></div>', unsafe_allow_html=True)


def _ustad_mizan_ozeti() -> str:
    """Yüklü mizanın ve denetim bulgularının kısa özetini ÜSTAD'a verir."""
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
    """Her sayfada o anki duruma göre Kıdemli Denetmen ÜSTAD'ın yönlendirme mesajını gösterir."""
    m = st.session_state.get("mizan")
    df = st.session_state.get("bulgu_df")
    fis_df = st.session_state.get("fis_df")
    yeni_h = st.session_state.get("yeni_hesaplar", {})
    bulgu_sayisi = len(df) if df is not None else 0

    if sayfa_kodu == "genel":
        if m is None:
            mesaj = (
                "Hoş geldiniz Volkan Üstadım. Denetime başlamak için üstteki <b>🧭 Kurgan Motoru</b> sekmesine geçin "
                "ve Excel/CSV mizan dosyasını yükleyin. Ben tüm hesapları 1'den 999'a kadar Tek Düzen Hesap Planı "
                "hiyerarşisine göre tarayıp size yol göstereceğim."
            )
        else:
            kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
            mesaj = (
                f"Şu an <b>{st.session_state.get('mizan_adi')}</b> mizanı açık. Toplam <b>{bulgu_sayisi}</b> bulgu "
                f"(<b>{kritik} Kritik</b>) tespit ettim. <b>⚖️ Mizan Hâkimi</b> sekmesinden düzeltme sonrası "
                f"mizanı inceleyebilir veya <b>🔗 Luca Entegrasyon</b> sekmesinden mahsup fişlerini alabilirsiniz."
            )

    elif sayfa_kodu == "kurgan":
        if m is None:
            mesaj = (
                "1. Adım: Mizan dosyanızı buraya yükleyin ve <b>🔍 Denetimi Başlat</b> butonuna tıklayın. "
                "Kenar çubuğunda API anahtarınız kayıtlıysa <b>AI ile tam mizan okuma</b> kutucuğunu işaretleyerek "
                "derin mevzuat analizi de yaptırabilirsiniz."
            )
        else:
            kritik = int((df["Risk Seviyesi"] == "Kritik").sum()) if df is not None and not df.empty else 0
            yuksek = int((df["Risk Seviyesi"] == "Yüksek").sum()) if df is not None and not df.empty else 0
            mesaj = (
                f"Tarama tamamlandı Üstadım! <b>{kritik} Kritik</b>, <b>{yuksek} Yüksek</b> riskli kalem tespit ettim. "
                f"Aşağıdaki tablodan kararları gözden geçirin; değiştirdiğiniz alan olursa <b>Kalıcı Kural Olarak Öğren</b> "
                f"butonuyla bana öğretebilirsiniz. Hazırsanız sonraki adım için <b>⚖️ Mizan Hâkimi</b> sekmesine geçelim."
            )

    elif sayfa_kodu == "hakim":
        mesaj = (
            "Burada mizanı kod hiyerarşisine göre renklendirdim Üstadım. <b>Kırmızı ve turuncu satırlar</b> Tek Düzen "
            "Hesap Planı'na aykırı kalemleri gösterir. Sağdaki <b>Düzeltme Sonrası Borç/Alacak/Bakiye</b> sütunlarından "
            "mahsup fişleri işlendikten sonra 191/391 KDV ve hazır değerlerin nasıl sıfırlandığını kontrol edin. "
            "Her şey tamamsa <b>🔗 Luca Entegrasyon</b> sekmesine geçip fişleri oluşturalım."
        )

    elif sayfa_kodu == "luca":
        if yeni_h and fis_df is None:
            mesaj = (
                "Önce 1. bölümdeki <b>Luca_Hesap_Plani_Aktarimi.csv</b> dosyasını indirip Luca'ya aktarın ki eksik alt "
                "hesaplar açılsın. Ardından 2. bölümde <b>🧾 Fişleri Oluştur</b> butonuna basarak KURGAN uyumlu "
                "resmî açıklamalarla mahsup fişlerini üretin."
            )
        elif fis_df is not None:
            mesaj = (
                f"Toplam <b>{fis_df['Fiş No'].nunique()} adet</b> mahsup fişi hazırlandı. Her fişin Evrak No'su kendi "
                f"içinde bütünleştirildi; Luca'ya aktarıp <b>Fiş Böl</b> dediğinizde tüm fişler dengeli şekilde tek tek "
                f"ayrılacaktır. <b>⬇️ Luca_Fis_Aktarimi.xlsx</b> dosyasını indirip aktarabilirsiniz."
            )
        else:
            mesaj = (
                "Mükellef adı ve Vergi/TC numarasını kontrol ettikten sonra <b>🧾 Fişleri Oluştur</b> butonuna basın. "
                "Tüm açıklamaları vergi incelemesi ve KURGAN kriterlerine uyumlu resmî dilde hazırlayacağım."
            )

    elif sayfa_kodu == "ogren":
        mesaj = (
            "Burada bana öğrettiğiniz tüm kalıcı kuralları görebilirsiniz Üstadım. Her kural sonraki denetimlerde "
            "zorunlu olarak uygulanır; hatalı olduğunu düşündüğünüz bir kuralı silerseniz o kural artık devreye girmez."
        )

    else:
        mesaj = "Size nasıl yardımcı olabilirim Üstadım? Aşağıdan bana doğrudan soru sorabilirsiniz."

    st.markdown(
        f'<div class="ustad-box">'
        f'<div class="ustad-title">🎓 ÜSTAD · Kıdemli YMM & Denetim Rehberi</div>'
        f'<div class="ustad-text">{mesaj}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    with st.expander("💬 ÜSTAD'a Danış (Canlı Denetmen Sohbeti)", expanded=False):
        st.session_state.setdefault("ustad_gecmis", [])
        for rol, icerik in st.session_state["ustad_gecmis"][-6:]:
            kim = "🧑‍💼 **Siz:**" if rol == "user" else "🎓 **ÜSTAD:**"
            st.markdown(f"{kim} {icerik}")

        c_soru, c_btn = st.columns([5, 1])
        soru = c_soru.text_input(
            "ÜSTAD'a sorunuzu yazın",
            placeholder="Örn: 108 kredi kartı alacak bakiyesini nasıl kapatmalıyız? / KURGAN riski var mı?",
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
                    cevap = f"AI bağlantısında geçici bir sorun oluştu ({str(e)[:100]}). Kenar çubuğundan API ayarlarınızı kontrol edebilirsiniz."
            else:
                cevap = (
                    "Volkan Üstadım, şu an AI bağlantısı kapalı görünüyor. Kenar çubuğundan API anahtarınızı girip "
                    "'AI desteğini kullan' kutucuğunu işaretlerseniz yüklü mizanınızdaki tüm hesapları tek tek "
                    "yorumlayıp size özel yevmiye maddeleri üretebilirim."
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
    sb.markdown("## 🎓 ÜSTAD & AI Ayarları")
    sb.selectbox("Hazır Sağlayıcı", list(ayarlar.SAGLAYICILAR), key="ayar_saglayici", on_change=_saglayici_degisti)
    sb.caption(ayarlar.SAGLAYICILAR[st.session_state["ayar_saglayici"]]["not"])
    sb.text_input("API Adresi", key="ayar_adres")
    sb.text_input("API Anahtarı", key="ayar_anahtar", type="password")
    sb.text_input("Model Adı", key="ayar_model")
    sb.slider("Sıcaklık", 0.0, 1.0, key="ayar_sicaklik", step=0.05)
    sb.checkbox("AI desteğini kullan", key="ayar_ai")
    sb.number_input("Atıl kasa limiti (TL)", min_value=0.0, step=500.0, key="ayar_kasa")
    ayar = {"saglayici": st.session_state["ayar_saglayici"], "api_adresi": st.session_state["ayar_adres"],
            "api_anahtari": st.session_state["ayar_anahtar"], "model": st.session_state["ayar_model"],
            "sicaklik": st.session_state["ayar_sicaklik"], "ai_kullan": st.session_state["ayar_ai"],
            "kasa_limiti": st.session_state["ayar_kasa"]}
    c1, c2 = sb.columns(2)
    if c1.button("💾 Ayarları Kaydet", width="stretch"):
        ayarlar.kaydet(ayar)
        sb.success("Ayarlar kaydedildi.")
    if c2.button("🔌 Bağlantıyı Test Et", width="stretch"):
        ok, mesaj = llm_client.baglanti_test(ayar)
        (sb.success if ok else sb.error)(mesaj)
    sb.markdown("---")
    sb.caption("ÜSTAD her ekranda mizan durumunu takip edip sizi yönlendirir.")
    return ayar


# ============================================================ genel bakış
def sayfa_genel_bakis(ayar: dict | None = None) -> None:
    hoşgeldin()
    ustad_yonlendir("genel", ayar)

    s = db.sayaclar()
    c = st.columns(4)
    metrik(c[0], s.get("denetim", 0), "Tamamlanan Denetim")
    metrik(c[1], s.get("bulgu", 0), "Tespit Edilen Bulgu")
    metrik(c[2], s.get("kural", 0), "Öğrenilen AI Kuralı")
    metrik(c[3], s.get("mevzuat", 0), "Mevzuat & Tebliğ Kaynağı")
    st.write("")

    m = st.session_state.get("mizan")
    df_aktif = st.session_state.get("bulgu_df")
    if m is not None and df_aktif is not None:
        rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(
            m, df_aktif, st.session_state.get("duzeltmeler", {}), st.session_state.get("yeni_hesaplar", {})
        )
        st.subheader(f"📌 Aktif Mizan Yönetici Özeti: {st.session_state.get('mizan_adi', '')}")
        a1, a2, a3, a4 = st.columns(4)
        metrik(a1, f"{kurgan_motor.risk_skoru(df_aktif):.0f} / 100", "KURGAN Risk Skoru")
        metrik(a2, f"{rapor['duzeltilen_fis_sayisi']} Fiş", "Otomatik Mahsup Kaydı")
        metrik(a3, f"{rapor['cari_oran']}", "Düzeltme Sonrası Cari Oran")
        metrik(a4, f"{rapor['kaldirac']}", "Düzeltme Sonrası Kaldıraç")
        st.write("")

        g_sol, g_sag = st.columns([3, 2])
        with g_sol:
            st.markdown("##### 📊 Hesap Gruplarına Göre Bulgu Dağılımı (1-9)")
            if not df_aktif.empty:
                grup_adlari = {
                    "1": "1 Dönen Varlıklar", "2": "2 Duran Varlıklar",
                    "3": "3 Kısa Vadeli Borç", "4": "4 Uzun Vadeli Borç",
                    "5": "5 Özkaynaklar", "6": "6 Gelir Tablosu",
                    "7": "7 Maliyet Hesapları", "9": "9 Nazım Hesaplar",
                }
                g_seri = df_aktif["Hesap Kodu"].astype(str).str.strip().str[0].map(grup_adlari).fillna("Diğer / Genel")
                g_sayim = g_seri.value_counts().rename_axis("Hesap Grubu").reset_index(name="Bulgu Sayısı")
                st.bar_chart(g_sayim.set_index("Hesap Grubu"), height=230, color="#6d28d9")
            else:
                st.success("Aktif mizanda riskli bulgu bulunmuyor.")

        with g_sag:
            st.markdown("##### 🛡️ E-Defter & Banka Uygunluk Özeti")
            edef_durum = "✅ Hazır" if rapor["edefter_uygun"] else "⚠️ Manuel Kayıt Bekliyor"
            ozet_satirlar = [
                f"• **Taranan Hesap:** {rapor['toplam_hesap']} adet ({rapor['detay_hesap_sayisi']} muavin)",
                f"• **Kalan Ters Bakiye:** {rapor['ters_kalan_sayisi']} adet",
                f"• **KDV & Maliyet Açığı:** {rapor['kdv_kalan_sayisi'] + rapor['maliyet_kalan_sayisi']} adet",
                f"• **E-Defter Uygunluk:** {edef_durum}",
            ]
            st.info((chr(10) * 2).join(ozet_satirlar))

    st.subheader("📅 2026 Mevzuat & Kurgan Denetim Hatırlatmaları")
    k = st.columns(4)
    kart(k[0], "Kasa & 131 Adat", "Dönem sonu atıl kasa ve ortak cari hesapları sıfırlanmalı, emsal faiz faturalandırılmalıdır.")
    kart(k[1], "Binek Oto %30 KKEG", "GVK md. 40 uyarınca yakıt, bakım ve amortisman giderlerinin %30'u 950/951 nazımda izlenmelidir.")
    kart(k[2], "Finansman Kısıtlaması", "Yabancı kaynağı özkaynağı aşan firmalarda 780 giderlerinin %10'u KKEG dikkate alınmalıdır.")
    kart(k[3], "E-Defter Berat Kontrolü", "191/391 KDV ve 6xx/7xx kapanış kayıtları tamamlanmadan GİB beratı oluşturulmamalıdır.")
    st.write("")

    st.subheader("📜 Son Tamamlanan Denetimler")
    g = db.gecmis().head(8)
    if g.empty:
        st.info("Henüz kayıtlı denetim yok. İlk denetiminizi başlatmak için **AI Kurgan Ajanı (1-999)** sekmesine geçin.")
    else:
        st.dataframe(g, width="stretch", hide_index=True)


# ============================================================ kurgan motoru
def _bulgu_goster(ayar):
    df = st.session_state["bulgu_df"]
    d = st.session_state["denge"]
    c = st.columns(5)
    metrik(c[0], len(df), "Toplam bulgu")
    metrik(c[1], int((df["Risk Seviyesi"] == "Kritik").sum()), "🔴 Kritik")
    metrik(c[2], int((df["Risk Seviyesi"] == "Yüksek").sum()), "🟠 Yüksek")
    metrik(c[3], int((df["Risk Seviyesi"] == "Orta").sum()), "🟡 Orta")
    metrik(c[4], f"{kurgan_motor.risk_skoru(df):.0f}/100", "Risk skoru")
    st.write("")
    if d["dengeli"]:
        st.success(f"Mizan dengeli. Borç/Alacak toplamı: {ortak.tr_bicim(d['borc'])} TL")
    else:
        st.error(f"Mizan DENGESİZ. Fark: {ortak.tr_bicim(d['fark'])} TL (bakiye farkı {ortak.tr_bicim(d['bakiye_fark'])} TL)")
    for u in st.session_state["mizan_uyari"]:
        st.caption("ℹ️ " + u)
    for h in st.session_state.get("ai_hata", []):
        st.warning("AI uyarısı: " + h)

    rapor = kurgan_motor.ajan_tam_uygunluk_denetimi(
        st.session_state["mizan"], df, st.session_state.get("duzeltmeler", {}), st.session_state.get("yeni_hesaplar", {})
    )
    st.markdown("#### 🤖 Otonom TDHP Denetim Ajanı & Uygunluk Sertifikası (1-999)")
    a1, a2, a3, a4 = st.columns(4)
    kart(a1, "1 · TDHP Tarama", f"{rapor['toplam_hesap']} hesap ({rapor['ana_hesap_sayisi']} ana/ara, {rapor['detay_hesap_sayisi']} muavin) tarandı.")
    kart(a2, "2 · Karşılık & Virman", f"{rapor['duzeltilen_fis_sayisi']} adet TDHP uyumlu mahsup fişi oluşturuldu.")
    kart(a3, "3 · 1-999 Otokontrol", f"Kalan ters bakiye: {rapor['ters_kalan_sayisi']} | KDV/Maliyet açık: {rapor['kdv_kalan_sayisi'] + rapor['maliyet_kalan_sayisi']}")
    kart(a4, "4 · Nihai Uygunluk", f"Cari Oran: {rapor['cari_oran']} | Kaldıraç: {rapor['kaldirac']}")
    st.write("")
    eksik_listesi = rapor.get("fissiz_uyarilar", [])
    if rapor["edefter_uygun"] and rapor["banka_uygun"]:
        st.success(
            f"✅ **MİZAN E-DEFTER VE BANKAYA GÖNDERİLMEYE TAM UYGUNDUR:** "
            f"1-999 tüm ana, ara ve muavin kırılımlar Tek Düzen Hesap Planı'na uygun hale getirildi; "
            f"ters bakiye, KDV ve maliyet kapanış hatası kalmadı (Cari Oran: {rapor['cari_oran']})."
        )
    elif rapor["tdhp_uygun"] and not eksik_listesi:
        st.warning(
            f"⚠️ **E-DEFTERE UYGUN / BANKA KREDİ RİSKİ:** "
            f"1-999 tüm hesaplar TDHP'ye uygun kapatıldı; ancak **Kaldıraç Oranı ({rapor['kaldirac']})** yüksek "
            f"(veya Cari Oran {rapor['cari_oran']} sınırda) olduğu için banka değerlendirmesinde borç/özkaynak dengesi güçlendirilmelidir."
        )
    elif rapor["tdhp_uygun"] and eksik_listesi:
        st.warning(
            f"⚠️ **TDHP HESAPLARI KAPATILDI ANCAK {len(eksik_listesi)} ADET MANUEL KAYIT EKSİK:** "
            f"Otomatik virmanlar yapıldı fakat belge gerektiren şu kalemler tamamlanmadan E-Defter/Banka onayı verilmez: "
            + " | ".join(eksik_listesi[:5])
        )
    else:
        nedenler = []
        if rapor.get("gelir_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['gelir_kalan_sayisi']} adet 6xx gelir tablosu hesabı henüz 690/590'a kapatılmamış")
        if rapor.get("kdv_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['kdv_kalan_sayisi']} adet KDV hesabı açık")
        if rapor.get("maliyet_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['maliyet_kalan_sayisi']} adet maliyet hesabı yansıtılmamış")
        if rapor.get("ters_kalan_sayisi", 0) > 0:
            nedenler.append(f"{rapor['ters_kalan_sayisi']} adet ters bakiye kalmış")
        if eksikler := rapor.get("fissiz_uyarilar", []):
            nedenler.append("Belge/kayıt bekleyen kritik/yüksek bulgular: " + " | ".join(eksikler[:5]))
        if rapor.get("kaldirac", 0) > 2.5:
            nedenler.append(f"Banka kredi riski: Kaldıraç Oranı ({rapor['kaldirac']}) yüksek (eşik <= 2.50)")
        st.warning("⚠️ **E-DEFTER / BANKA ONAYI İÇİN TAMAMLANMASI GEREKENLER:** " + " | ".join(nedenler))

    st.markdown("#### Bulgu tablosu (düzenlenebilir)")
    st.caption("1-999 hesap taraması, ters bakiye, kapanması gereken hesaplar ve diğer tüm bulgular burada listelenir. "
               "Alanları değiştirirseniz **Kalıcı Kural Olarak Öğren** butonu çıkar.")
    duz = st.data_editor(
        df, key="bulgu_editor", hide_index=True, width="stretch", num_rows="fixed",
        disabled=["Bulgu No", "Hesap Kodu", "Hesap Adı", "Kaynak"],
        column_config={"Risk Seviyesi": st.column_config.SelectboxColumn(options=kurgan_motor.RISKLER),
                       "Detay Açıklama": st.column_config.TextColumn(width="large"),
                       "Bulgu": st.column_config.TextColumn(width="large")})
    st.session_state["bulgu_df"] = duz
    degisen = ogren.degisiklikleri_bul(st.session_state["bulgu_orj"], duz, "Bulgu No", ogren.BULGU_ALANLARI)
    if degisen:
        st.success(f"🧠 {len(degisen)} alanda değişiklik algılandı! Aşağıdaki butona basarak yapay zekaya kalıcı olarak öğretebilirsiniz.")
    if st.button("🧠 Değişiklikleri Yapay Zekaya Kalıcı Kural Olarak Öğret", key="ogren_bulgu", disabled=not bool(degisen)):
        n = ogren.kaydet(degisen, "kurgan")
        st.session_state["bulgu_orj"] = duz.copy()
        st.success(f"{n} kural kaydedildi; sonraki denetimlerde zorunlu kural olarak uygulanacak.")

    b1, b2 = st.columns(2)
    b1.download_button("⬇️ CSV indir", duz.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       "Kurgan_Denetim_Sonucu.csv", "text/csv", width="stretch")
    if b2.button("🗂️ Geçmişe kaydet", width="stretch"):
        db.gecmis_ekle(st.session_state.get("muk_ad") or "Adsız mükellef", st.session_state.get("muk_donem", ""),
                       st.session_state.get("mizan_adi", ""), kurgan_motor.risk_skoru(duz), duz)
        st.success("Denetim geçmişe kaydedildi.")


def sayfa_kurgan(ayar: dict) -> None:
    hero("🧭 Kurgan Motoru (1-999)", "Mizan yükleyin; tüm hesaplar Tek Düzen Hesap Planı'na göre tek tek taransın.")
    ustad_yonlendir("kurgan", ayar)
    dosya = st.file_uploader("Mizan dosyası (Excel / CSV)", type=["xlsx", "xls", "xlsm", "csv"], key="mizan_dosya")
    ai_acik = st.checkbox("AI ile tam mizan okuma (tüm satırlar grup grup AI'ya gönderilir)",
                          value=llm_client.hazir_mi(ayar), disabled=not llm_client.hazir_mi(ayar),
                          help="Kenar çubuğunda API anahtarı girili ve 'AI desteğini kullan' işaretli olmalıdır.")
    if st.button("🔍 Denetimi Başlat", type="primary", disabled=dosya is None):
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
            st.toast(f"{uygulanan} alanda öğrenilmiş kural otomatik uygulandı.")
        st.rerun()
    if st.session_state.get("bulgu_df") is not None:
        _bulgu_goster(ayar)
    else:
        st.info("Başlamak için bir mizan dosyası yükleyip **Denetimi Başlat**'a basın.")


# ============================================================ mizan hâkimi
def _mh_bakiye(m, kodlar, taraf="borc"):
    y = m.yapraklar
    alt = y[y["k3"].isin(kodlar) | y["k3"].apply(lambda k: any(k.startswith(x) for x in kodlar))]
    return float(alt["bakiye"].sum()) if taraf == "borc" else float(-alt["bakiye"].sum())


def sayfa_mizan_hakimi(ayar: dict) -> None:
    hero("⚖️ Mizan Hâkimi & Canlı Simülasyon",
         "Kod hiyerarşisi denetimi, TDHP'ye aykırı satırların renklendirilmesi ve düzeltme sonrası mizan görünümü.")
    ustad_yonlendir("hakim", ayar)
    if st.session_state.get("mizan") is None:
        st.info("Önce **Kurgan Motoru** sekmesinde bir mizan denetleyin.")
        return

    m = st.session_state["mizan"]
    df_denetim = st.session_state.get("bulgu_df", pd.DataFrame())
    duzeltmeler = st.session_state.get("duzeltmeler", {})
    yeni_hesaplar = st.session_state.get("yeni_hesaplar", {})

    st.subheader("📋 Canlı Mizan Denetimi & Düzeltme Sonrası Görünüm")
    sim_df = kurgan_motor.mizan_hiyerarsi_ve_simulasyon(m, df_denetim, duzeltmeler, yeni_hesaplar)

    f1, f2, f3 = st.columns([2, 2, 2])
    filtre_durum = f1.multiselect(
        "Duruma göre filtrele",
        ["Kritik", "Yüksek", "Orta", "Düşük", "Yeni Hesap", "Uygun"],
        default=["Kritik", "Yüksek", "Orta", "Düşük", "Yeni Hesap", "Uygun"],
    )
    sadece_yaprak = f2.checkbox("Sadece Muavin / Detay Hesapları Göster", value=False)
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
            "Kritik": "background-color: #fee2e2; color: #7f1d1d; font-weight: 600;",
            "Yüksek": "background-color: #ffedd5; color: #7c2d12; font-weight: 500;",
            "Orta": "background-color: #fef9c3; color: #713f12;",
            "Düşük": "background-color: #e0f2fe; color: #0c4a6e;",
            "Yeni Hesap": "background-color: #dcfce7; color: #14532d; font-weight: 600;",
        }
        stil = renk_haritasi.get(durum, "")
        if row["Seviye"] in ("Ana Grup", "Ana Hesap") and not stil:
            stil = "background-color: #f8fafc; font-weight: 700;"
        return [stil] * len(row)

    st.caption(
        "🔴 **Kırmızı:** Kritik TDHP/Hiyerarşi Aykırılığı · 🟠 **Turuncu:** Yüksek Risk / Ters Bakiye · "
        "🟡 **Sarı:** Orta Risk · 🟢 **Yeşil:** Düzeltme İçin Açılan Yeni Hesap"
    )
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
        height=480,
    )

    st.download_button(
        "⬇️ Öncesi / Sonrası Karşılaştırmalı Mizanı İndir (CSV)",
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

    ekle("Cari Oran", dv / kvb if kvb else None, 1.0, "ust",
         "Dönen Varlıklar / Kısa Vadeli Borçlar (Düzeltme Sonrası)")
    ekle("Asit-Test (Likidite) Oranı", (dv - stok) / kvb if kvb else None, 0.8, "ust",
         "(Dönen Varlıklar - Stoklar) / Kısa Vadeli Borçlar")
    ekle("Nakit Oranı", nakit / kvb if kvb else None, 0.2, "ust",
         "Hazır Değerler / Kısa Vadeli Borçlar")
    ekle("Kaldıraç (Borç / Özkaynak)", (kvb + uvb) / ozk if ozk else None, 2.0, "alt",
         "(Kısa Vadeli + Uzun Vadeli Borçlar) / Özkaynaklar — düşük olması beklenir")
    ekle("Özkaynak Oranı", ozk / aktif if aktif else None, 0.3, "ust",
         "Özkaynaklar / Toplam Aktif")
    ekle("Net İşletme Sermayesi", dv - kvb, 0.0, "ust",
         "Dönen Varlıklar - Kısa Vadeli Borçlar (TL)")
    ekle("Ticari Alacak / Dönen Varlık", alacak / dv if dv else None, 0.5, "alt",
         "Ticari Alacaklar / Dönen Varlıklar — tahsilat riski göstergesi")

    oran_df = pd.DataFrame(oranlar)
    oran_renk = {
        "UYGUN": "background-color:#dcfce7;color:#14532d;font-weight:700;",
        "RİSKLİ": "background-color:#fef9c3;color:#713f12;font-weight:600;",
        "KRİTİK": "background-color:#fee2e2;color:#7f1d1d;font-weight:700;",
        "HESAPLANAMADI": "background-color:#f1f5f9;color:#475569;",
    }

    def _oran_renk(row):
        return [oran_renk.get(row["Durum"], "")] * len(row)

    st.markdown("#### 📈 Düzeltme Sonrası Finansal Oranlar & Banka Uygunluk")
    st.dataframe(
        oran_df.style.apply(_oran_renk, axis=1).format(
            {"Değer": "{:,.2f}", "Eşik": "{:,.2f}"}, na_rep="-"),
        width="stretch",
        hide_index=True,
    )
    st.download_button(
        "⬇️ Finansal Oranları İndir (CSV)",
        oran_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "Finansal_Oranlar.csv",
        "text/csv",
        width="stretch",
    )

    eksik_oranlar = oran_df[oran_df["Durum"] != "UYGUN"]
    if eksik_oranlar.empty:
        st.success("✅ Tüm finansal oranlar eşik değerlerini karşılıyor; mizan banka kredi değerlendirmesine uygundur.")
    else:
        st.warning(
            "⚠️ Eşiği karşılamayan oranlar: "
            + " | ".join(f"{r['Oran']} ({r['Durum']})" for _, r in eksik_oranlar.iterrows())
        )

    st.markdown("#### 📑 Denetim Ajanı Uygunluk Özeti")
    o1, o2, o3, o4 = st.columns(4)
    kart(o1, "TDHP Uygunluk", "✅ Tam" if rapor.get("tdhp_uygun") else "⚠️ Eksik kayıt var")
    kart(o2, "E-Defter Uygunluk", "✅ Hazır" if rapor.get("edefter_uygun") else "⚠️ Manuel kayıt bekliyor")
    kart(o3, "Banka Uygunluk", "✅ Uygun" if rapor.get("banka_uygun") else "⚠️ Kaldıraç/cari oran sınırda")
    kart(o4, "Otomatik Mahsup", f"{rapor.get('duzeltilen_fis_sayisi', 0)} adet fiş oluşturuldu")


# ============================================================ luca entegrasyonu
def _fis_uretici_bul():
    """Mahsup fişi üreten fonksiyonu modüllerde arar (varsa)."""
    for mod in (luca, kurgan_motor):
        for ad in ("fisleri_olustur", "fis_olustur", "mahsup_fisleri_olustur", "fisleri_hazirla", "fis_uret"):
            fn = getattr(mod, ad, None)
            if callable(fn):
                return fn
    return None


def sayfa_luca(ayar: dict | None = None) -> None:
    hero("🔗 Luca Entegrasyonu", "Hesap planı aktarımı, mahsup fişleri ve Luca'ya aktarım dosyaları.")
    ustad_yonlendir("luca", ayar)
    if st.session_state.get("mizan") is None:
        st.info("Önce **Kurgan Motoru** sekmesinde bir mizan denetleyin.")
        return

    yeni_h = st.session_state.get("yeni_hesaplar", {}) or {}

    st.markdown("### 1️⃣ Luca Hesap Planı Aktarımı")
    if yeni_h:
        hp_df = pd.DataFrame(
            [{"Hesap Kodu": str(k), "Hesap Adı": str(v)}
             for k, v in sorted(yeni_h.items(), key=lambda kv: str(kv[0]))]
        )
        st.dataframe(hp_df, width="stretch", hide_index=True)
        st.download_button(
            "⬇️ Luca_Hesap_Plani_Aktarimi.csv",
            hp_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
            "Luca_Hesap_Plani_Aktarimi.csv", "text/csv", width="stretch")
    else:
        st.info("Düzeltme için açılması gereken yeni hesap yok; mevcut hesap planı yeterli görünüyor.")

    st.markdown("### 2️⃣ Mahsup Fişleri")
    st.session_state.setdefault("muk_ad", "")
    st.session_state.setdefault("muk_vkn", "")
    st.session_state.setdefault("muk_donem", "")
    m1, m2, m3 = st.columns([2, 2, 1])
    m1.text_input("Mükellef Adı / Ünvanı", key="muk_ad")
    m2.text_input("Vergi / TC Kimlik No", key="muk_vkn")
    m3.text_input("Dönem", key="muk_donem", placeholder="2026")

    if st.button("🧾 Fişleri Oluştur", type="primary", width="stretch"):
        uretici = _fis_uretici_bul()
        if uretici is None:
            st.error(
                "Fiş üretme fonksiyonu bulunamadı. `modules/luca_entegrasyon.py` içine "
                "`fisleri_olustur(mizan, duzeltmeler, yeni_hesaplar)` fonksiyonunu ekleyin."
            )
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
                        st.error(f"Fiş üretilirken hata oluştu: {e}")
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
                st.warning("Fiş üretici bir tablo döndürmedi.")

    fis_df = st.session_state.get("fis_df")
    if fis_df is not None and not fis_df.empty:
        fis_sayisi = fis_df["Fiş No"].nunique() if "Fiş No" in fis_df.columns else len(fis_df)
        st.markdown(f"**Toplam {fis_sayisi} adet mahsup fişi hazır.**")
        st.dataframe(fis_df, width="stretch", hide_index=True, height=380)
        b1, b2 = st.columns(2)
        b1.download_button("⬇️ Luca_Fis_Aktarimi.csv",
                           fis_df.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           "Luca_Fis_Aktarimi.csv", "text/csv", width="stretch")
        try:
            from io import BytesIO
            tampon = BytesIO()
            fis_df.to_excel(tampon, index=False)
            b2.download_button("⬇️ Luca_Fis_Aktarimi.xlsx", tampon.getvalue(),
                               "Luca_Fis_Aktarimi.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               width="stretch")
        except Exception as e:
            b2.caption(f"Excel üretilemedi ({e}); CSV dosyasını kullanabilirsiniz.")


# ============================================================ sürekli öğrenme
def sayfa_ogrenme(ayar: dict | None = None) -> None:
    """Öğrenilen kalıcı kuralları gösterir ve yönetir."""
    hero("🧠 Sürekli Öğrenme Merkezi",
         "Bana öğrettiğiniz kalıcı kurallar burada birikir; her yeni denetimde otomatik uygulanır.")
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

    # --- kural listesi (modül hangi fonksiyonu sunuyorsa onu kullanır) ---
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

    st.markdown("#### 📚 Öğrenilen Kalıcı Kurallar")
    if not goster_df.empty:
        st.dataframe(goster_df, width="stretch", hide_index=True, height=320)
    else:
        st.info(
            "Henüz kayıtlı kural yok. **Kurgan Motoru** sekmesinde bulgu tablosunu düzenleyip "
            "**🧠 Değişiklikleri Yapay Zekaya Kalıcı Kural Olarak Öğret** butonuna bastığınızda "
            "kurallar burada listelenir."
        )

    st.markdown("#### 🧾 AI Prompt Hafızası (tüm denetimlere uygulanan kurallar)")
    try:
        metin = (ogren.prompt_metni() or "").strip()
    except Exception as e:
        metin = ""
        st.warning(f"Prompt hafızası okunamadı: {e}")
    if metin:
        st.code(metin, language="markdown")
        st.download_button("⬇️ Kural Hafızasını İndir (TXT)", metin.encode("utf-8-sig"),
                           "Ogrenilmis_Kurallar.txt", "text/plain", width="stretch")
    else:
        st.caption("Prompt hafızası şu an boş.")

    st.markdown("#### ⚙️ Yönetim")
    y1, y2 = st.columns(2)
    if y1.button("🔄 Listeyi Yenile", width="stretch"):
        st.rerun()
    silici = None
    for ad in ("kurallari_sifirla", "kurallari_sil", "sifirla", "temizle"):
        fn = getattr(ogren, ad, None)
        if callable(fn):
            silici = fn
            break
    if silici is not None:
        if y2.button("🗑️ Tüm Kuralları Sil", width="stretch", type="secondary"):
            try:
                silici()
                st.success("Kural hafızası temizlendi.")
                st.rerun()
            except Exception as e:
                st.error(f"Silinemedi: {e}")
    else:
        y2.caption("Bu modülde toplu silme desteği tanımlı değil.")


# ============================================================ yedek sayfa koruması
def __getattr__(name: str):
    """app.py'nin çağırdığı tanımsız sayfa fonksiyonları uygulamayı çökertmesin."""
    if name.startswith("sayfa_"):
        def _yedek_sayfa(ayar: dict | None = None, *args, **kwargs) -> None:
            ad = name.replace("sayfa_", "").replace("_", " ").title()
            hero(f"🚧 {ad}", "Bu ekran henüz yeniden oluşturulmadı.")
            st.info(
                f"`{name}` fonksiyonu `modules/ui.py` içinde tanımlı değil. Diğer sekmeleri kullanabilirsiniz; "
                "bu ekranı geri istiyorsanız fonksiyonu modüle ekleyin."
            )
        _yedek_sayfa.__name__ = name
        return _yedek_sayfa
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")