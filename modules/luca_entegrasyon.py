"""Luca entegrasyonu: hesap planı aktarım CSV'si (cp1254, ;) ve MF muhasebe fişi XLSX üretimi."""
from __future__ import annotations

import io
import re
from datetime import date, datetime

import pandas as pd
from openpyxl import Workbook, load_workbook

from . import kurgan_motor, llm_client, ortak

HESAP_PLANI_SUTUNLARI = [
    "Hesap Kodu*", "Hesap Adı*", "Vergi No", "Vergi Dairesi", "T.C. Kimlik No",
    "Adres", "Döviz", "E-Posta", "Kdv Oran", "Kdv Hesap Kodu"
]

FIS_SUTUNLARI = [
    "Fiş No", "Fiş Tarihi", "Fiş Açıklama", "Hesap Kodu", "Evrak No", "Evrak Tarihi",
    "Detay Açıklama", "Borç", "Alacak", "Miktar", "Belge Türü", "Para Birimi",
    "Kur", "Döviz Tutar", "TC/Vergi No"
]

SABLON_CSV = ortak.KLASORLER["sablonlar"] / "örnek hesap planı aktarım.csv"
SABLON_XLSX = ortak.KLASORLER["sablonlar"] / "örnek fiş aktarım.xlsx"
SABLON_SAYFA = "Fiş Aktarım Şablon"
FMT_TARIH, FMT_TUTAR, FMT_MIKTAR, FMT_KUR = "dd/mm/yyyy", "#,##0.00", "#,##0.0000", "#,##0.00000000"


_GENEL_MAHIYET_TABLOSU = {
    ("101", "103"): "VERILEN CEK HESABINA SINIFLANDIRMA VIRMANI",
    ("103", "101"): "ALINAN CEK HESABINA SINIFLANDIRMA VIRMANI",
    ("108", "300"): "KREDI KARTI POS TAHSILAT MUTABAKAT VIRMANI",
    ("108", "309"): "POS VE MALI BORC TAHAKKUK MUTABAKAT VIRMANI",
    ("108", "329"): "POS TAHSILAT FARKININ 329 HESABA VIRMANI",
    ("108", "340"): "KREDI KARTLI AVANS TAHSILATININ 340 VIRMANI",
    ("120", "340"): "ALINAN SIPARIS AVANSININ 340 HESABA VIRMANI",
    ("120", "320"): "ALACAK BAKIYELI MUSTERININ SATICIYA VIRMANI",
    ("120", "329"): "ALACAK BAKIYELI MUSTERININ 329 HESABA VIRMANI",
    ("120", "336"): "MUSTERI FAZLA ODEMESININ 336 HESABA VIRMANI",
    ("121", "321"): "ALACAK SENEDI TERS BAKIYE BORC SENEDI VIRMANI",
    ("121", "340"): "AVANS SENEDININ 340 HESABA SINIFLANDIRMASI",
    ("126", "326"): "DEPOZITO VE TEMINAT HESABI SINIFLAMA VIRMANI",
    ("127", "329"): "DIGER TICARI ALACAK BORC MUTABAKAT VIRMANI",
    ("131", "100"): "KASA SAYIM FAZLASININ ORTAK CARIYE VIRMANI",
    ("131", "331"): "ORTAK CARI ALACAK BAKIYE 331 HESABA VIRMANI",
    ("135", "335"): "PERSONELE ODENEN AVANSIN 135 HESABA VIRMANI",
    ("136", "336"): "DIGER ALACAK VE BORC HESABI MUTABAKAT VIRMANI",
    ("150", "150"): "ILK MADDE MALZEME ALIS IADE GRUP ICI VIRMANI",
    ("152", "152"): "MAMUL HESABI DONEM SONU GRUP ICI NETLESTIRME",
    ("153", "153"): "ALISTAN IADE FATURASI TICARI MAL VIRMANI",
    ("159", "320"): "VERILEN SIPARIS AVANSININ 159 HESABA VIRMANI",
    ("159", "329"): "SATICI AVANS BAKIYELERININ 159 HESABA VIRMANI",
    ("159", "340"): "SIPARIS AVANS HESAPLARI MUTABAKAT VIRMANI",
    ("180", "361"): "PESIN ODENEN SGK PRIMININ 180 HESABA VIRMANI",
    ("180", "381"): "GELECEK AYLAR GIDER TAHAKKUK MUTABAKAT VIRMANI",
    ("181", "380"): "GELIR VE GIDER TAHAKKUK HESAPLARI VIRMANI",
    ("193", "360"): "PESIN ODENEN VERGININ 193 HESABA VIRMANI",
    ("196", "335"): "PERSONELE ODENEN IS AVANSININ 196 VIRMANI",
    ("196", "195"): "PERSONEL VE IS AVANSLARI SINIFLAMA VIRMANI",
    ("300", "309"): "BANKA KREDILERI VE MALI BORC MUTABAKAT VIRMANI",
    ("320", "120"): "BORC BAKIYELI SATICININ ALICILARA VIRMANI",
    ("320", "159"): "AVANS MAHSUBU SONRASI CARI MUTABAKAT VIRMANI",
    ("321", "121"): "BORC SENEDI TERS BAKIYE ALACAK SENEDI VIRMANI",
    ("326", "126"): "ALINAN VE VERILEN DEPOZITO MUTABAKAT VIRMANI",
    ("331", "131"): "AYNI ORTAGA AIT BORC ALACAK CARI MAHSUBU",
    ("335", "196"): "PERSONEL UCRET VE AVANS HESAPLARI MAHSUBU",
    ("336", "136"): "DIGER BORC VE ALACAK HESAPLARI CARI MAHSUBU",
    ("340", "120"): "ALINAN AVANS VE ALICILAR HESABI MAHSUBU",
    ("340", "159"): "ALINAN VE VERILEN SIPARIS AVANS MAHSUBU",
    ("360", "193"): "ODENECEK VE PESIN ODENEN VERGI MAHSUBU",
    ("361", "180"): "SGK PRIM TAHAKKUK VE PESIN ODEME MAHSUBU",
    ("654", "129"): "VUK 323 SUPHELI TICARI ALACAK KARSILIGI",
    ("950", "951"): "KANUNEN KABUL EDILMEYEN GIDER NAZIM KAYDI",
}

def sablon_hazirla() -> None:
    ortak.klasorleri_olustur()
    if not SABLON_CSV.exists():
        SABLON_CSV.write_bytes((";".join(HESAP_PLANI_SUTUNLARI) + "\r\n").encode("cp1254"))
    yeniden_olustur = not SABLON_XLSX.exists()
    if not yeniden_olustur:
        try:
            wb_test = load_workbook(SABLON_XLSX, read_only=True)
            ws_test = wb_test.active
            ilk_satir = [str(c.value or "").strip() for c in next(ws_test.iter_rows(max_row=1))]
            if "Fi? A??klama" not in ilk_satir or "TC/Vergi No" not in ilk_satir:
                yeniden_olustur = True
            wb_test.close()
        except Exception:
            yeniden_olustur = True
    if yeniden_olustur:
        wb = Workbook()
        ws = wb.active
        ws.title = SABLON_SAYFA
        ws.append(FIS_SUTUNLARI)
        genislikler = [10, 12, 38, 16, 14, 12, 48, 16, 16, 12, 14, 12, 12, 16, 16]
        for i, w in enumerate(genislikler, 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = w
        wb.save(SABLON_XLSX)

def _csv_basliklari() -> list[str]:
    try:
        ilk = SABLON_CSV.read_bytes().decode("cp1254").splitlines()[0]
        basliklar = [b.strip() for b in ilk.split(";") if b.strip()]
        return basliklar or HESAP_PLANI_SUTUNLARI
    except (OSError, IndexError, UnicodeDecodeError):
        return HESAP_PLANI_SUTUNLARI

def hesap_plani_df(yeni_hesaplar: dict[str, str], mevcut_kodlar: set[str] | None = None) -> pd.DataFrame:
    basliklar = _csv_basliklari()
    mevcut = mevcut_kodlar or set()
    tum_kodlar: dict[str, str] = {}
    for kod, ad in yeni_hesaplar.items():
        if kod not in mevcut:
            tum_kodlar[kod] = ad
        parcalar = kod.split(".")
        for i in range(1, len(parcalar)):
            ust = ".".join(parcalar[:i])
            if ust not in mevcut and ust not in tum_kodlar:
                k3 = ortak.kod3(ust)
                gercek_ad = kurgan_motor.HESAP_ADI.get(k3, f"{k3} HESABI")
                tum_kodlar[ust] = gercek_ad
    satirlar = []
    for kod in sorted(tum_kodlar, key=lambda k: (ortak.kod3(k), len(k), k)):
        satir = {b: "" for b in basliklar}
        for b in basliklar:
            n = ortak.norm_ad(b).replace("*", "")
            if n.startswith("hesap kodu"):
                satir[b] = kod
            elif n.startswith("hesap adi"):
                satir[b] = ortak.luca_ascii(tum_kodlar[kod])
        satirlar.append(satir)
    return pd.DataFrame(satirlar, columns=basliklar)

def hesap_plani_csv(df: pd.DataFrame) -> bytes:
    metin = df.to_csv(index=False, sep=";", lineterminator="\r\n")
    return metin.encode("cp1254", errors="replace")

def _mahiyet_aciklamasi(fis: dict) -> str:
    baslik = ortak.luca_ascii(fis.get("aciklama", "")).upper()
    satirlar = fis.get("satirlar", [])
    borclar = [s for s in satirlar if float(s.get("borc", 0.0)) > 0]
    alacaklar = [s for s in satirlar if float(s.get("alacak", 0.0)) > 0]
    b_k3_list = [ortak.kod3(str(s.get("kod", ""))) for s in borclar]
    a_k3_list = [ortak.kod3(str(s.get("kod", ""))) for s in alacaklar]
    b_k3, a_k3 = set(b_k3_list), set(a_k3_list)
    tum_k3 = b_k3 | a_k3
    if "KDV" in baslik or ("191" in tum_k3 and "391" in tum_k3):
        if "360" in a_k3:
            return "DONEM SONU ODENECEK KDV TAHAKKUK KAYDI"
        if "190" in b_k3:
            return "DONEM SONU DEVREDEN KDV TAHAKKUK KAYDI"
        return "DONEM SONU KDV HESAPLARI MAHSUP KAYDI"
    if "YANSITMA" in baslik:
        return "DONEM SONU MALIYET GIDER YANSITMA KAYDI"
    if "254" in b_k3:
        return "TASIT ALIM BEDELININ 254 HESABA SINIFLAMASI"
    if "255" in b_k3:
        return "DEMIRBAS BEDELININ 255 HESABA SINIFLAMASI"
    if b_k3_list and a_k3_list:
        cift = (b_k3_list[0], a_k3_list[0])
        if cift in _GENEL_MAHIYET_TABLOSU:
            return _GENEL_MAHIYET_TABLOSU[cift]
        b_ana = kurgan_motor.HESAP_ADI.get(b_k3_list[0], b_k3_list[0]).replace("(-)", "").strip()
        a_ana = kurgan_motor.HESAP_ADI.get(a_k3_list[0], a_k3_list[0]).replace("(-)", "").strip()
        return f"{a_ana[:18]} -> {b_ana[:18]} VIRMAN"
    return baslik[:48]

def _fallback_aciklama(fis: dict) -> tuple[str, str]:
    detay = ortak.luca_ascii(_mahiyet_aciklamasi(fis)).upper()[:48]
    return detay, "MF"

def ai_aciklamalari(fisler: list[dict], ayar: dict, kural_metni: str = "") -> tuple[list[tuple[str, str]], str]:
    yedek = [_fallback_aciklama(f) for f in fisler]
    if not fisler or not llm_client.hazir_mi(ayar):
        return yedek, "Genel muhasebe mahiyetine uygun oz Turkce aciklamalar uygulandi."
    ozet = "\n".join(f"{i}. {f['aciklama']} | " + "; ".join(f"{s['kod']} ({s['ad']}) {'B' if s['borc'] else 'A'}:{ortak.tr_bicim(s['borc'] or s['alacak'])}" for s in f["satirlar"]) for i, f in enumerate(fisler))
    sistem = 'Sen Turkiye de calisan kidemli bir yeminli mali musavirsin. Verilen her mahsup fisi icin islemin gercek muhasebe mahiyetini anlatan, KURGAN denetim kriterlerine uygun, akici, oz Turkce ve en fazla 46 karakterlik bir yevmiye aciklamasi yaz. SADECE JSON dizi dondur: [{"no":0,"detay":"..."}].'
    try:
        yanit = llm_client.sohbet(ayar, sistem, f"[ZORUNLU KURALLAR]\n{kural_metni or '(yok)'}\n\n[FISLER]\n{ozet}")
        veri = llm_client.json_ayikla(yanit)
        if isinstance(veri, list):
            sonuc = list(yedek)
            for o in veri:
                if isinstance(o, dict) and isinstance(o.get("no"), int) and 0 <= o["no"] < len(fisler):
                    temiz_detay = ortak.luca_ascii(str(o.get("detay") or yedek[o["no"]][0])).upper()[:48]
                    sonuc[o["no"]] = (temiz_detay, "MF")
            return sonuc, "AI muhasebe mahiyet aciklamalari eklendi."
        return yedek, "Genel muhasebe mahiyetine uygun oz Turkce aciklamalar uygulandi."
    except llm_client.AIHata:
        return yedek, "Genel muhasebe mahiyetine uygun oz Turkce aciklamalar uygulandi."

def fis_df_olustur(fisler: list[dict], tarih: date, ayar: dict | None = None, kural_metni: str = "", mukellef: str = "", vkn: str = "") -> tuple[pd.DataFrame, str]:
    aciklamalar, durum = ai_aciklamalari(fisler, ayar or {}, kural_metni)
    satirlar = []
    vkn_temiz = re.sub(r"\D", "", str(vkn or ""))
    for fis_no, (fis, (mahiyet_detay, _)) in enumerate(zip(fisler, aciklamalar), 1):
        evrak_no_str = f"{fis_no:06d}"
        temiz_aciklama = ortak.luca_ascii(mahiyet_detay).upper()[:48]
        for s in fis["satirlar"]:
            satirlar.append({
                "Fiş No": fis_no, "Fiş Tarihi": tarih, "Fiş Açıklama": temiz_aciklama,
                "Hesap Kodu": s["kod"], "Evrak No": evrak_no_str, "Evrak Tarihi": tarih,
                "Detay Açıklama": temiz_aciklama, "Borç": round(s["borc"], 2), "Alacak": round(s["alacak"], 2),
                "Miktar": 0.0, "Belge Türü": "MF", "Para Birimi": "TRY", "Kur": 0.0, "Döviz Tutar": 0.0, "TC/Vergi No": vkn_temiz,
            })
    return pd.DataFrame(satirlar, columns=FIS_SUTUNLARI), durum


def dogrula(df: pd.DataFrame) -> list[str]:
    hatalar = []
    if df.empty:
        return ["Fiş tablosu boş."]
    for no, g in df.groupby("Fiş No"):
        fark = round(float(g["Borç"].sum()) - float(g["Alacak"].sum()), 2)
        if abs(fark) > 0.005:
            hatalar.append(f"Fiş {no}: borç-alacak farkı {ortak.tr_bicim(fark)} TL.")
        if (g["Belge Türü"].astype(str).str.upper() != "MF").any():
            hatalar.append(f"Fiş {no}: belge türü MF olmalı.")
    for i, r in df.iterrows():
        satir = f"Satır {i + 1} (Fiş {r['Fiş No']})"
        for alan in ("Fiş No", "Fiş Tarihi", "Hesap Kodu", "Fiş Açıklama", "Evrak No", "Evrak Tarihi"):
            if str(r[alan]).strip() in ("", "NaT", "None", "nan"):
                hatalar.append(f"{satir}: '{alan}' boş.")
        if r["Borç"] < 0 or r["Alacak"] < 0:
            hatalar.append(f"{satir}: negatif tutar.")
        if r["Borç"] == 0 and r["Alacak"] == 0:
            hatalar.append(f"{satir}: borç ve alacak birlikte sıfır.")
        if r["Borç"] > 0 and r["Alacak"] > 0:
            hatalar.append(f"{satir}: aynı satırda hem borç hem alacak var.")
    return hatalar


def _esle(baslik: str) -> str | None:
    n = ortak.norm_ad(str(baslik or "")).replace("*", "").strip()
    sozluk = [
        ("fis no", "Fiş No"),
        ("fis tarih", "Fiş Tarihi"),
        ("fis aciklama", "Fiş Açıklama"),
        ("hesap kodu", "Hesap Kodu"),
        ("evrak no", "Evrak No"),
        ("evrak tarih", "Evrak Tarihi"),
        ("belge no", "Evrak No"),
        ("belge tarih", "Evrak Tarihi"),
        ("detay", "Detay Açıklama"),
        ("aciklama", "Fiş Açıklama"),
        ("borc", "Borç"),
        ("alacak", "Alacak"),
        ("miktar", "Miktar"),
        ("belge tur", "Belge Türü"),
        ("para birimi", "Para Birimi"),
        ("doviz tutar", "Döviz Tutar"),
        ("doviz", "Para Birimi"),
        ("kur", "Kur"),
        ("vergi no", "TC/Vergi No"),
        ("tc", "TC/Vergi No"),
    ]
    for anahtar, hedef in sozluk:
        if anahtar in n:
            return hedef
    return None


def fis_xlsx(df: pd.DataFrame) -> bytes:
    sablon_hazirla()
    wb = load_workbook(SABLON_XLSX)
    ws = wb[SABLON_SAYFA] if SABLON_SAYFA in wb.sheetnames else wb.worksheets[0]
    bas = 1
    for i in range(1, min(8, ws.max_row) + 1):
        if any(_esle(c.value) == "Hesap Kodu" for c in ws[i]):
            bas = i
            break
    sutunlar = {c.column: _esle(c.value) for c in ws[bas] if c.value is not None}
    bicimler = {
        kol: {
            "Fiş Tarihi": FMT_TARIH,
            "Evrak Tarihi": FMT_TARIH,
            "Borç": FMT_TUTAR,
            "Alacak": FMT_TUTAR,
            "Miktar": FMT_MIKTAR,
            "Kur": FMT_KUR,
            "Döviz Tutar": FMT_TUTAR,
        }.get(alan)
        for kol, alan in sutunlar.items()
    }
    if ws.max_row > bas:
        ws.delete_rows(bas + 1, ws.max_row - bas)
    for i, r in enumerate(df.to_dict("records"), bas + 1):
        for kol, alan in sutunlar.items():
            if alan is None:
                continue
            v = r.get(alan, "")
            if isinstance(v, pd.Timestamp):
                v = v.to_pydatetime()
            elif isinstance(v, str) and alan in ("Fiş Tarihi", "Evrak Tarihi"):
                try:
                    v = datetime.strptime(v.strip()[:10], "%Y-%m-%d")
                except ValueError:
                    pass
            if isinstance(v, date) and not isinstance(v, datetime):
                v = datetime(v.year, v.month, v.day)
            if alan in ("Borç", "Alacak", "Miktar", "Kur", "Döviz Tutar") and v in ("", None):
                v = 0.0
            c = ws.cell(i, kol, v)
            if bicimler.get(kol):
                c.number_format = bicimler[kol]
    tampon = io.BytesIO()
    wb.save(tampon)
    return tampon.getvalue()


def fis_csv(df: pd.DataFrame) -> bytes:
    cikti = df.copy()
    for k in ("Fiş Tarihi", "Evrak Tarihi"):
        cikti[k] = pd.to_datetime(cikti[k]).dt.strftime("%d/%m/%Y")
    for k in ("Borç", "Alacak", "Döviz Tutar"):
        if k in cikti.columns:
            cikti[k] = cikti[k].map(lambda x: f"{float(x):.2f}".replace(".", ","))
    return cikti.to_csv(index=False, sep=";", lineterminator="\r\n").encode("cp1254", errors="replace")


def dosya_adi_temiz(metin: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.\- ]", "", ortak.luca_ascii(metin)).strip().replace(" ", "_") or "Mukellef"
