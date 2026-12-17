"""Kurgan Risk & Tek Düzen Denetim Motoru (1-999 Genel Muhasebe Denetimi)."""
from __future__ import annotations
import re
import pandas as pd
from . import llm_client, ortak
from .analyzer import Mizan, denge_kontrol

BULGU_SUTUNLARI = [
    "Bulgu No", "Hesap Kodu", "Hesap Adı", "Risk Seviyesi", "Bulgu",
    "VUK/Tek Düzen Dayanağı", "Olası Ceza Türü", "Denetmen Çözüm Kararı",
    "Detay Açıklama", "Belge Türü", "Kaynak",
]
RISKLER = ["Düşük", "Orta", "Yüksek", "Kritik"]
RISK_PUAN = {"Kritik": 10, "Yüksek": 6, "Orta": 3, "Düşük": 1}
TOLERANS = 1.0
TEBLIG = "Tek Düzen Muhasebe Sistemi Uygulama Genel Tebliği (Sıra No: 1)"
KORUMALI_HESAPLAR = {"102"}

HESAP_ADI = {
    "100": "KASA", "101": "ALINAN CEKLER", "102": "BANKALAR",
    "103": "VERILEN CEKLER VE OD.DEM.(-)", "108": "DIGER HAZIR DEGERLER",
    "110": "HISSE SENETLERI", "120": "ALICILAR", "121": "ALACAK SENETLERI",
    "122": "ALACAK SENETLERI REESKONTU (-)", "126": "VERILEN DEPOZITO VE TEMINATLAR",
    "127": "DIGER TICARI ALACAKLAR", "128": "SUPHELI TICARI ALACAKLAR",
    "129": "SUPHELI TICARI ALACAKLAR KARSILIGI (-)",
    "131": "ORTAKLARDAN ALACAKLAR", "135": "PERSONELDEN ALACAKLAR",
    "136": "DIGER CESITLI ALACAKLAR", "150": "ILK MADDE VE MALZEME",
    "152": "MAMULLER", "153": "TICARI MALLAR", "159": "VERILEN SIPARIS AVANSLARI",
    "180": "GELECEK AYLARA AIT GIDERLER", "181": "GELIR TAHAKKUKLARI",
    "190": "DEVREDEN KDV", "191": "INDIRILECEK KDV",
    "193": "PESIN ODENEN VERGILER VE FONLAR", "195": "IS AVANSLARI",
    "196": "PERSONEL AVANSLARI", "254": "TASITLAR", "255": "DEMIRBASLAR",
    "256": "DIGER MADDI DURAN VARLIKLAR", "257": "BIRIKMIS AMORTISMANLAR (-)",
    "258": "YAPILMAKTA OLAN YATIRIMLAR", "268": "BIRIKMIS AMORTISMANLAR (-)",
    "278": "BIRIKMIS TUKENME PAYLARI (-)", "300": "BANKA KREDILERI",
    "309": "DIGER MALI BORCLAR", "320": "SATICILAR", "321": "BORC SENETLERI",
    "322": "BORC SENETLERI REESKONTU (-)", "326": "ALINAN DEPOZITO VE TEMINATLAR",
    "329": "DIGER TICARI BORCLAR", "331": "ORTAKLARA BORCLAR",
    "335": "PERSONELE BORCLAR", "336": "DIGER CESITLI BORCLAR",
    "340": "ALINAN SIPARIS AVANSLARI", "360": "ODENECEK VERGI VE FONLAR",
    "361": "ODENECEK SOSYAL GUVENLIK KESINTILERI", "380": "GELECEK AYLARA AIT GELIRLER",
    "381": "GIDER TAHAKKUKLARI", "391": "HESAPLANAN KDV", "500": "SERMAYE",
    "501": "ODENMEMIS SERMAYE (-)", "590": "DONEM NET KARI", "591": "DONEM NET ZARARI (-)", "600": "YURTICI SATISLAR", "690": "DONEM KARI VEYA ZARARI", "692": "DONEM NET KARI VEYA ZARARI",
    "610": "SATISTAN IADELER (-)", "621": "SATILAN TICARI MALLAR MALIYETI (-)",
    "622": "SATILAN HIZMET MALIYETI (-)", "630": "ARASTIRMA VE GELISTIRME GIDERLERI (-)",
    "631": "PAZARLAMA SATIS VE DAGITIM GIDERLERI (-)",
    "632": "GENEL YONETIM GIDERLERI (-)", "660": "KISA VADELI BORCLANMA GIDERLERI (-)",
    "654": "KARSILIK GIDERLERI (-)", "689": "DIGER OLAGANDISI GIDER VE ZARARLAR (-)",
    "710": "DIREKT ILK MADDE VE MALZEME GIDERLERI", "720": "DIREKT ISCILIK GIDERLERI",
    "730": "GENEL URETIM GIDERLERI", "740": "HIZMET URETIM MALIYETI",
    "750": "ARASTIRMA VE GELISTIRME GIDERLERI",
    "760": "PAZARLAMA SATIS VE DAGITIM GIDERLERI", "770": "GENEL YONETIM GIDERLERI",
    "780": "FINANSMAN GIDERLERI", "950": "KKEG NAZIM HESABI",
    "951": "KKEG NAZIM KARSILIK HESABI",
}

MALIYET_YANSITMA = {
    "710": ("711", "152"), "720": ("721", "152"), "730": ("731", "152"),
    "740": ("741", "622"), "750": ("751", "630"), "760": ("761", "631"),
    "770": ("771", "632"), "780": ("781", "660"),
}

_ALACAK_DOGAL_1_2 = {
    "103", "119", "122", "124", "129", "137", "139", "158", "199",
    "222", "224", "229", "237", "239", "241", "243", "244", "246",
    "247", "249", "257", "268", "278",
}
_BORC_DOGAL_3_4_5 = {"302", "308", "322", "371", "402", "408", "422", "501", "503", "580", "591"}
_ALACAK_DOGAL_6 = {"600", "601", "602", "671", "679"} | {str(i) for i in range(640, 650)}
_ETKISIZ = {"690", "692", "590"}
KAPANMASI_GEREKEN_6 = {str(i) for i in range(600, 700)}
KAPANMASI_GEREKEN_7 = {str(i) for i in range(700, 800)}
KAPANMASI_GEREKEN_OZEL = {"191", "391"}

_PLAKA_RE = re.compile(r"\b\d{2}\s?[A-ZÇĞİÖŞÜ]{1,3}\s?\d{2,5}\b", re.IGNORECASE)
_TASIT_KELIMELER = (
    "OTOMOBIL", "OTOMOTIV", "TAŞIT", "TASIT", "ARAC", "ARAÇ", "BINEK",
    "KAMYON", "PANELVAN", "MINIBUS", "OTOBUS", "MOTOSIKLET", "KAMYONET",
    "CEKICI", "TRAKTOR", "IS MAKINESI",
)
_DEMIRBAS_KELIMELER = ("DEMIRBAS", "MOBILYA", "BILGISAYAR", "YAZICI", "TELEFON", "KLIMA", "BUZDOLABI")

# Tüm TDHP hesap grupları için genel karşılık haritası (100-599 arası bütün bilanço hesaplarını kapsar)
TDHP_ADAY_HAVUZU = {
    "100": ["331", "131", "336"],
    "101": ["103", "121", "120"],
    "103": ["101", "321", "320"],
    "108": ["300", "309", "329", "340"],
    "120": ["340", "320", "329", "336"],
    "121": ["321", "101", "340"],
    "126": ["326", "336"],
    "127": ["329", "336", "340"],
    "131": ["331", "336"],
    "135": ["335", "196", "336"],
    "136": ["336", "331"],
    "159": ["340", "320", "329"],
    "180": ["381", "361", "336"],
    "181": ["380", "336"],
    "193": ["360", "371", "136"],
    "195": ["335", "196", "336"],
    "196": ["335", "135", "336"],
    "300": ["309", "331", "336", "127"],
    "309": ["300", "127", "136"],
    "320": ["159", "120", "127", "136"],
    "321": ["121", "103", "159"],
    "326": ["126", "136"],
    "329": ["159", "127", "136"],
    "331": ["131", "136"],
    "335": ["196", "135", "336"],
    "336": ["136", "131"],
    "340": ["159", "120", "127"],
    "360": ["193", "136"],
    "361": ["180", "136", "335"],
    "380": ["181", "136"],
    "381": ["180", "336"],
}
KRITIK = {"100", "101", "108", "131", "136", "191", "391", "331", "600"}
YUKSEK = {"120", "320", "329", "153", "257", "129", "340", "159", "360", "361", "335", "336", "254", "255", "300"}


def dogal_yon(kod_veya_k3: str) -> str | None:
    s = str(kod_veya_k3).strip()
    if not s:
        return None
    if s in ("1", "2", "10", "11", "12", "13", "15", "18", "19", "22", "24", "25", "26", "27", "28", "29"):
        return "B"
    if s in ("3", "4", "5", "30", "32", "33", "34", "36", "37", "38", "39", "40", "42", "43", "44", "47", "48", "49", "50", "52", "54", "57", "58", "59"):
        return "A"
    k3 = ortak.kod3(s)
    if not k3.isdigit() or len(k3) != 3 or k3 in _ETKISIZ:
        return None
    g = k3[0]
    if g in "12":
        return "A" if k3 in _ALACAK_DOGAL_1_2 else "B"
    if g in "345":
        return "B" if k3 in _BORC_DOGAL_3_4_5 else "A"
    if g == "6":
        return "A" if k3 in _ALACAK_DOGAL_6 else "B"
    if g == "7":
        return "A" if k3.startswith("79") else "B"
    return None


def _yukselt(risk: str, adim: int = 1) -> str:
    return RISKLER[min(RISKLER.index(risk) + adim, 3)]


def _risk_tutar(taban: str, tutar: float) -> str:
    if tutar >= 1_000_000:
        return _yukselt(taban)
    if tutar < 5_000 and taban != "Kritik":
        return RISKLER[max(RISKLER.index(taban) - 1, 0)]
    return taban


def _anlamsal_hedef(ad: str) -> str | None:
    u = ortak.norm_ad(ad)
    if _PLAKA_RE.search(u) or any(k in u for k in _TASIT_KELIMELER):
        return "254"
    if any(k in u for k in _DEMIRBAS_KELIMELER):
        return "255"
    return None


def _kelime_kumesi(metin: str) -> set[str]:
    temiz = re.sub(r"[^A-Z0-9\s]", " ", ortak.luca_ascii(metin).upper())
    stop = {"VE", "ILE", "ICIN", "HESABI", "HESAP", "TL", "USD", "EUR", "LTD", "STI", "AS", "SAN", "TIC"}
    return {w for w in temiz.split() if len(w) >= 3 and w not in stop}


class Motor:
    def __init__(self, m: Mizan, ayar: dict | None = None, donem_sonu: str = ""):
        self.m = m
        self.ayar = ayar or {}
        self.donem_sonu = donem_sonu
        self.kasa_limiti = float(self.ayar.get("kasa_limiti", 5000.0))
        self.bulgular: list[dict] = []
        self.duzeltmeler: dict[int, dict] = {}
        self._sira = 0
        self._stil = m.alt_hesap_stili()
        self._yeni: dict[str, str] = {}
        # Tüm hesapların anlık net bakiyesi (Borç - Alacak)
        self._canli_net: dict[str, float] = {str(r["kod"]): float(r["bakiye"]) for _, r in m.yapraklar.iterrows()}
        # Bir düzeltme fişinde işlenen veya kapatılan hesapların listesi
        self._kapatilan_hesaplar: set[str] = set()

    def _fis_uygula(self, satirlar: list[dict]) -> None:
        for s in satirlar:
            k = str(s["kod"])
            self._canli_net[k] = round(self._canli_net.get(k, 0.0) + float(s.get("borc", 0.0)) - float(s.get("alacak", 0.0)), 2)

    def _ekle(self, kod, ad, risk, bulgu, dayanak, ceza, cozum, detay, belge, kaynak="Kural", duzeltme=None):
        self._sira += 1
        self.bulgular.append({
            "Bulgu No": self._sira, "Hesap Kodu": kod, "Hesap Adı": ad,
            "Risk Seviyesi": risk, "Bulgu": bulgu, "VUK/Tek Düzen Dayanağı": dayanak,
            "Olası Ceza Türü": ceza, "Denetmen Çözüm Kararı": cozum,
            "Detay Açıklama": detay, "Belge Türü": belge, "Kaynak": kaynak,
        })
        if duzeltme:
            self.duzeltmeler[self._sira] = duzeltme
            self._fis_uygula(duzeltme.get("satirlar", []))
        return self._sira

    def hesap_coz(self, k3: str, ek: str = "", ad: str = "") -> str:
        if k3 in KORUMALI_HESAPLAR:
            k3 = "331"
        kodlar = self.m.kodlar | set(self._yeni)
        alt_var, ayrac, hane = self._stil
        ana_ad = HESAP_ADI.get(k3, f"{k3} HESABI")
        if ek:
            hedef, ad_h = k3 + ek, (ortak.luca_ascii(ad) or ana_ad)
        else:
            mevcut = list(self.m.satirlar(k3)["kod"]) + [k for k in self._yeni if ortak.kod3(k) == k3 and k != k3]
            if mevcut:
                return mevcut[0]
            hedef = f"{k3}{ayrac}{'1'.zfill(hane)}" if alt_var else k3
            ad_h = ana_ad
        if hedef not in kodlar:
            if hedef != k3 and k3 not in kodlar:
                self._yeni[k3] = ana_ad
            self._yeni[hedef] = ad_h
            self._canli_net.setdefault(hedef, 0.0)
        return hedef

    def mizan_ici_en_uygun_hesap(self, kaynak_kod: str, kaynak_ad: str, bakiye: float) -> tuple[str, str]:
        """Tüm mizan genelinde canlı bakiyeye bakarak en uygun TDHP karşılığını bulur."""
        k3 = ortak.kod3(kaynak_kod)
        tutar = abs(bakiye)
        kaynak_kelimeler = _kelime_kumesi(kaynak_ad)
        en_iyi_aday, en_yuksek_puan = None, 0

        aday_k3_listesi = TDHP_ADAY_HAVUZU.get(k3, [])
        if not aday_k3_listesi:
            if k3.startswith("10"):
                aday_k3_listesi = ["300", "309", "329", "340"]
            elif k3[0] in "12":
                aday_k3_listesi = ["340", "320", "329", "336"]
            elif k3[0] in "345":
                aday_k3_listesi = ["159", "120", "127", "136"]
            else:
                aday_k3_listesi = ["336", "136"]
        aday_k3_listesi = [c for c in aday_k3_listesi if c not in KORUMALI_HESAPLAR]

        for _, r in self.m.yapraklar.iterrows():
            hedef_kod, hedef_k3 = str(r["kod"]), str(r["k3"])
            if hedef_kod == kaynak_kod or hedef_k3 in KORUMALI_HESAPLAR or hedef_k3 not in aday_k3_listesi:
                continue
            # Daha önce sıfırlanarak kapatılmış bir hesabı asla karşı bacak olarak tekrar seçme!
            if hedef_kod in self._kapatilan_hesaplar:
                continue

            hedef_ad = str(r["ad"])
            hedef_bak = self._canli_net.get(hedef_kod, float(r["bakiye"]))
            puan = 10 + (len(aday_k3_listesi) - aday_k3_listesi.index(hedef_k3)) * 5

            ortak_kelime = kaynak_kelimeler & _kelime_kumesi(hedef_ad)
            if ortak_kelime:
                puan += len(ortak_kelime) * 25

            # Canlı bakiyesi hâlâ ters yönde bekleyen hesap varsa mahsup önceliği ver
            if (bakiye < 0 and hedef_bak > TOLERANS) or (bakiye > 0 and hedef_bak < -TOLERANS):
                puan += 20
                if abs(abs(hedef_bak) - tutar) <= max(tutar * 0.25, 1000.0):
                    puan += 30

            if float(r["borc"]) > 0 or float(r["alacak"]) > 0:
                puan += 8

            if puan > en_yuksek_puan:
                en_yuksek_puan, en_iyi_aday = puan, (hedef_kod, hedef_ad)

        if en_iyi_aday and en_yuksek_puan >= 25:
            return en_iyi_aday

        birincil_k3 = aday_k3_listesi[0]
        ek, ad_ek = "", ""
        if k3 in ("120", "320", "329", "159", "340") and birincil_k3 in ("120", "320", "159", "340"):
            parcalar = kaynak_kod.split(".")
            if len(parcalar) > 1:
                ek, ad_ek = "." + ".".join(parcalar[1:]), kaynak_ad
        secilen_kod = self.hesap_coz(birincil_k3, ek, ad_ek)
        return secilen_kod, self._ad_bul(secilen_kod)

    def _fis(self, tur, aciklama, satirlar, belge="Mahsup Fişi Dayanak Notu"):
        return {"tur": tur, "aciklama": aciklama, "belge": belge, "satirlar": satirlar}

    def _satir(self, kod, borc=0.0, alacak=0.0, ad=""):
        return {"kod": kod, "ad": ad or self._ad_bul(kod), "borc": round(borc, 2), "alacak": round(alacak, 2)}

    def _ad_bul(self, kod):
        r = self.m.df[self.m.df["kod"] == kod]
        if not r.empty:
            return ortak.luca_ascii(str(r.iloc[0]["ad"]))
        return self._yeni.get(kod) or HESAP_ADI.get(ortak.kod3(kod), kod)

    def calistir(self) -> tuple[pd.DataFrame, dict]:
        # Sıralama: Önce genel yapı & grup içi mahsuplar, sonra ters bakiyeler, en son genel 1-999 otokontrol
        for kural in (
            self.k_denge,
            self.k_hesap_taramasi,
            self.k_anlamsal_siniflandirma,
            self.k_grup_ici_mahsup,
            self.k_ters_bakiye,
            self.k_kdv,
            self.k_kasa, self.k_ortak_sifirla,
            self.k_ortak_hesaplar,
            self.k_amortisman,
            self.k_reeskont,
            self.k_supheli,
            self.k_stok_maliyet,
            self.k_maliyet_hesaplari, self.k_gelir_tablosu_kapanis,
            self.k_kkeg,
            self.k_doviz,
            self.k_nazim,
            self.k_otokontrol,
        ):
            kural()
        df = pd.DataFrame(self.bulgular, columns=BULGU_SUTUNLARI)
        if not df.empty:
            df["_s"] = df["Risk Seviyesi"].map({r: i for i, r in enumerate(RISKLER)})
            df = df.sort_values(["_s", "Bulgu No"], ascending=[False, True]).drop(columns="_s").reset_index(drop=True)
        return df, self.duzeltmeler

    def k_denge(self):
        d = denge_kontrol(self.m)
        if abs(d["fark"]) >= TOLERANS:
            self._ekle("-", "MİZAN TOPLAMLARI", "Kritik", "Borç toplamı alacak toplamına eşit değil", TEBLIG, "Defter/kayıt düzeni hatası", "Eksik/fazla kaydı bulup düzeltin.", f"Borç {ortak.tr_bicim(d['borc'])}, alacak {ortak.tr_bicim(d['alacak'])}.", "Yevmiye/Muavin defteri")
        if abs(d["bakiye_fark"]) >= TOLERANS:
            self._ekle("-", "MİZAN BAKİYELERİ", "Kritik", "Borç bakiyeleri alacak bakiyelerine eşit değil", TEBLIG, "Defter/kayıt düzeni hatası", "Bakiye farkına neden olan hesapları bulun.", f"Borç bakiye {ortak.tr_bicim(d['borc_bakiye'])}, alacak bakiye {ortak.tr_bicim(d['alacak_bakiye'])}.", "Muavin defter")

    def k_hesap_taramasi(self):
        for _, r in self.m.yapraklar.iterrows():
            k3, kod, ad = r["k3"], r["kod"], r["ad"]
            bak, borc, alacak = float(r["bakiye"]), float(r["borc"]), float(r["alacak"])
            if abs(borc) < TOLERANS and abs(alacak) < TOLERANS and abs(bak) > TOLERANS:
                self._ekle(kod, ad, "Orta", "Hareketsiz hesapta bakiye var", TEBLIG, "Bilgi amaçlı", "Hesabın devir kaydını kontrol edin.", f"{kod} bakiyesi {ortak.tr_bicim(bak)} TL.", "Muavin defter")
            if k3 in MALIYET_YANSITMA or k3 in KAPANMASI_GEREKEN_OZEL:
                continue
            if False and k3 in KAPANMASI_GEREKEN_6:
                self._ekle(kod, ad, "Yüksek", "Dönem sonunda kapanması gereken 6'lı grup hesapta bakiye kalmış", TEBLIG, "Gelir tablosu hesapları kapanmamış", f"{kod} hesabı 690/692'ye devredilmelidir.", f"{kod} bakiyesi {ortak.tr_bicim(bak)} TL.", "Dönem sonu kapanış fişi")
            if k3 in KAPANMASI_GEREKEN_7 and abs(bak) > TOLERANS and not k3.startswith("79"):
                self._ekle(kod, ad, "Yüksek", "Dönem sonunda kapanması gereken 7'li grup hesapta bakiye kalmış", TEBLIG, "Maliyet hesapları yansıtılmamış", f"{kod} hesabı 711-781 ile kapatılmalıdır.", f"{kod} bakiyesi {ortak.tr_bicim(bak)} TL.", "Maliyet yansıtma fişi")

    def k_anlamsal_siniflandirma(self):
        for _, r in self.m.yapraklar.iterrows():
            kod, k3, ad = str(r["kod"]), r["k3"], r["ad"]
            bak = self._canli_net.get(kod, float(r["bakiye"]))
            if abs(bak) < TOLERANS:
                continue
            hedef = _anlamsal_hedef(ad)
            if hedef is None or hedef == k3:
                continue
            if not (k3.startswith(("25", "26", "27", "15", "7")) or hedef in ("254", "255")):
                continue
            tutar = abs(bak)
            hedef_kod = self.hesap_coz(hedef, r["ek"], r["ad"])
            sat = [self._satir(hedef_kod, borc=tutar), self._satir(kod, alacak=tutar, ad=ad)] if bak > 0 else [self._satir(kod, borc=tutar, ad=ad), self._satir(hedef_kod, alacak=tutar)]
            self._kapatilan_hesaplar.add(kod)
            self._ekle(kod, ad, _risk_tutar("Yüksek", tutar), f"Yanlış hesapta sınıflandırma: '{ad}' kalemi {hedef} hesabında izlenmeli", f"{TEBLIG}; VUK md. 227", "Amortisman/vergi matrahı hatası riski", f"Kalem {hedef} hesabına virmanlanır.", f"{kod} bakiyesi {ortak.tr_bicim(tutar)} TL.", "Taşıt ruhsatı / fatura", duzeltme=self._fis("MF", f"{kod} {hedef} SINIFLAMA VIRMANI", sat))

    def k_grup_ici_mahsup(self):
        """Aynı kişi/kuruma ait karşılıklı hesapları (131/331, 136/336, 120/320) kendi içinde netleştirir."""
        y = self.m.yapraklar
        for a3, b3 in (("131", "331"), ("136", "336"), ("120", "320")):
            borclu = y[y["k3"] == a3]
            alacakli = y[y["k3"] == b3]
            kullanilan = set()
            for _, ra in borclu.iterrows():
                ka = str(ra["kod"])
                ba = self._canli_net.get(ka, float(ra["bakiye"]))
                if ba <= TOLERANS:
                    continue
                eslesen = None
                for i, rb in alacakli.iterrows():
                    kb = str(rb["kod"])
                    bb = self._canli_net.get(kb, float(rb["bakiye"]))
                    if i not in kullanilan and bb < -TOLERANS and ((ra["ek"] and ra["ek"] == rb["ek"]) or ortak.norm_ad(ra["ad"]) == ortak.norm_ad(rb["ad"])):
                        eslesen = (i, rb, bb)
                        break
                if not eslesen:
                    continue
                kullanilan.add(eslesen[0])
                rb, bb = eslesen[1], eslesen[2]
                kb = str(rb["kod"])
                tutar = min(ba, -bb)
                sat = [self._satir(kb, borc=tutar, ad=rb["ad"]), self._satir(ka, alacak=tutar, ad=ra["ad"])]
                self._ekle(ka, ra["ad"], _risk_tutar("Orta", tutar), f"Aynı cari/ortak için {a3} borç ve {b3} alacak bakiyesi birlikte duruyor", f"{TEBLIG}; KVK md. 12-13", "Cari hesap mutabakat/örtülü kazanç riski", f"Karşılıklı bakiyeler mahsup edilir ({ka} / {kb}).", f"Mahsup tutarı {ortak.tr_bicim(tutar)} TL.", "Cari hesap mutabakatı", duzeltme=self._fis("MF", f"{ka} {kb} KARSILIKLI CARI MAHSUBU", sat))

    def _grup_ici_ana_hesap(self, k3: str, haric_kod: str, yon: str) -> tuple[str, str]:
        """Aynı 3 haneli grup içinde (ör. 153) doğal yönde en yüksek bakiyeli ana/muavin hesabı bulur."""
        en_kod, en_ad, en_tutar = "", "", 0.0
        for _, r in self.m.satirlar(k3).iterrows():
            k = str(r["kod"])
            if k == haric_kod:
                continue
            b = self._canli_net.get(k, float(r["bakiye"]))
            if yon == "B" and b > en_tutar:
                en_kod, en_ad, en_tutar = k, str(r["ad"]), b
            elif yon == "A" and b < -en_tutar:
                en_kod, en_ad, en_tutar = k, str(r["ad"]), abs(b)
        if en_kod:
            return en_kod, en_ad
        yeni_k = self.hesap_coz(k3)
        return yeni_k, self._ad_bul(yeni_k)

    def k_ters_bakiye(self):
        for _, r in self.m.yapraklar.iterrows():
            kod, k3 = str(r["kod"]), r["k3"]
            if k3 in KORUMALI_HESAPLAR:
                continue
            bak = self._canli_net.get(kod, float(r["bakiye"]))
            yon = dogal_yon(k3)
            if yon is None or abs(bak) < TOLERANS:
                continue
            if not ((yon == "B" and bak < -TOLERANS) or (yon == "A" and bak > TOLERANS)):
                continue

            tutar = abs(bak)
            fiili = "alacak" if bak < 0 else "borç"
            normal = "borç" if yon == "B" else "alacak"
            risk = _risk_tutar("Kritik" if k3 in KRITIK else "Yüksek" if k3 in YUKSEK else "Orta", tutar)

            # 150, 152, 153 stok hesaplarında alacak bakiyesi (alıştan iade / fiyat farkı) grup içi ana hesaba kapatılır
            if k3 in ("150", "152", "153") and bak < 0:
                hedef_kod, hedef_ad = self._grup_ici_ana_hesap(k3, kod, "B")
                sat = [self._satir(hedef_kod, borc=tutar, ad=hedef_ad), self._satir(kod, alacak=tutar, ad=r["ad"])]
                duzeltme = self._fis("MF", f"{kod} ALISTAN IADE {k3} VIRMANI", sat)
                cozum = f"{kod} ({r['ad']}) alacak bakiyesi ({ortak.tr_bicim(tutar)} TL), {k3} grubu içinde {hedef_kod} ({hedef_ad}) hesabına aktarılarak kapatılır."
            else:
                karsi_kod, karsi_ad = self.mizan_ici_en_uygun_hesap(kod, r["ad"], bak)
                if yon == "B":
                    sat = [self._satir(kod, borc=tutar, ad=r["ad"]), self._satir(karsi_kod, alacak=tutar, ad=karsi_ad)]
                else:
                    sat = [self._satir(karsi_kod, borc=tutar, ad=karsi_ad), self._satir(kod, alacak=tutar, ad=r["ad"])]
                duzeltme = self._fis("MF", f"{kod} TERS BAKIYE {karsi_kod} VIRMANI", sat)
                cozum = f"{kod} ({r['ad']}) hesabındaki {ortak.tr_bicim(tutar)} TL {fiili} bakiye sıfırlanarak {karsi_kod} ({karsi_ad}) hesabına virmanlanır."

            self._kapatilan_hesaplar.add(kod)
            dayan = f"{TEBLIG}; VUK md. 227" + ("; VUK md. 3/B" if k3.startswith("10") else "")
            ceza = "Hazır değerler alacak bakiyesi veremez; KURGAN inceleme riski" if k3.startswith("10") else "Bilanço düzeltmesi; VUK md. 352 usulsüzlük cezası riski"
            self._ekle(kod, r["ad"], risk, f"Ters bakiye: {normal} vermesi gereken hesap {fiili} bakiyeli", dayan, ceza, cozum, f"{kod} bakiyesi {ortak.tr_bicim(tutar)} TL {fiili} iken düzeltme kaydıyla sıfırlandı.", "Cari mutabakat / dekont", duzeltme=duzeltme)

    def k_kdv(self):
        s191, s391 = self.m.satirlar("191"), self.m.satirlar("391")
        b191 = sum(self._canli_net.get(str(r["kod"]), float(r["bakiye"])) for _, r in s191.iterrows())
        b391 = sum(-self._canli_net.get(str(r["kod"]), float(r["bakiye"])) for _, r in s391.iterrows())
        if b191 <= TOLERANS and b391 <= TOLERANS:
            return
        sat: list[dict] = []
        for _, r in s391.iterrows():
            k = str(r["kod"])
            bak = self._canli_net.get(k, float(r["bakiye"]))
            if bak < -TOLERANS:
                sat.append(self._satir(k, borc=abs(bak), ad=r["ad"]))
            elif bak > TOLERANS:
                sat.append(self._satir(k, alacak=abs(bak), ad=r["ad"]))
            self._kapatilan_hesaplar.add(k)
        for _, r in s191.iterrows():
            k = str(r["kod"])
            bak = self._canli_net.get(k, float(r["bakiye"]))
            if bak > TOLERANS:
                sat.append(self._satir(k, alacak=abs(bak), ad=r["ad"]))
            elif bak < -TOLERANS:
                sat.append(self._satir(k, borc=abs(bak), ad=r["ad"]))
            self._kapatilan_hesaplar.add(k)
        fark = round(b191 - b391, 2)
        if fark > TOLERANS:
            sat.append(self._satir(self.hesap_coz("190"), borc=fark))
            sonuc = f"191 ve 391 sıfırlandı; kalan {ortak.tr_bicim(fark)} TL 190 Devreden KDV'ye aktarıldı."
        elif fark < -TOLERANS:
            odenecek, b190 = abs(fark), float(self.m.bak("190"))
            if b190 > TOLERANS:
                mahsup_190 = min(b190, odenecek)
                sat.append(self._satir(self.hesap_coz("190"), alacak=mahsup_190))
                odenecek = round(odenecek - mahsup_190, 2)
            if odenecek > TOLERANS:
                sat.append(self._satir(self.hesap_coz("360"), alacak=odenecek))
            sonuc = f"191 ve 391 sıfırlandı; ödenecek KDV {ortak.tr_bicim(odenecek)} TL 360'a tahakkuk ettirildi."
        else:
            sonuc = "191 ve 391 birebir mahsup edilerek sıfırlandı."
        self._ekle("191/391", "KDV HESAPLARI", "Yüksek", "Dönem sonu KDV tahakkuku yapılmamış", "KDVK md. 29; " + TEBLIG, "KDV beyannamesi uyumsuzluğu riski", sonuc, f"191 borç {ortak.tr_bicim(b191)} TL, 391 alacak {ortak.tr_bicim(b391)} TL.", "KDV beyannamesi", duzeltme=self._fis("MF", "DONEM SONU KDV TAHAKKUK VE MAHSUBU", sat))

    def k_kasa(self):
        satir = self.m.satirlar("100")
        kasa_kod = str(satir.iloc[0]["kod"]) if not satir.empty else "100"
        kasa = self._canli_net.get(kasa_kod, self.m.bak("100"))
        if kasa > self.kasa_limiti + TOLERANS:
            fazla = kasa - self.kasa_limiti
            hedef = self.hesap_coz("131")
            sat = [self._satir(hedef, borc=fazla), self._satir(kasa_kod, alacak=fazla)]
            self._ekle("100", self.m.ad("100") or "KASA", _risk_tutar("Yüksek", fazla), f"Atıl kasa: {ortak.tr_bicim(self.kasa_limiti, 0)} TL limitinin üzerinde", "KVK md. 13", "Örtülü kazanç şüphesi", f"Banka hariç tutularak kasa fazlası ({ortak.tr_bicim(fazla)} TL) {hedef} hesabına aktarılır.", f"Kasa bakiyesi {ortak.tr_bicim(kasa)} TL.", "Kasa sayım tutanağı", duzeltme=self._fis("MF", "KASA FAZLASI ORTAKLAR CARI VIRMANI", sat))

    def k_ortak_sifirla(self):
        """131 ve 331 ortak cari hesaplarinda hic bakiye kalmamasini saglar."""
        sat: list[dict] = []
        net_131 = 0.0
        net_331 = 0.0
        for _, r in self.m.yapraklar.iterrows():
            kod, k3, ad = str(r["kod"]), r["k3"], r["ad"]
            bak = self._canli_net.get(kod, float(r["bakiye"]))
            if abs(bak) <= TOLERANS:
                continue
            if k3 == "131":
                if bak > 0:
                    sat.append(self._satir(kod, alacak=abs(bak), ad=ad))
                    net_131 += abs(bak)
                else:
                    sat.append(self._satir(kod, borc=abs(bak), ad=ad))
                    net_131 -= abs(bak)
                self._kapatilan_hesaplar.add(kod)
            elif k3 == "331":
                if bak < 0:
                    sat.append(self._satir(kod, borc=abs(bak), ad=ad))
                    net_331 += abs(bak)
                else:
                    sat.append(self._satir(kod, alacak=abs(bak), ad=ad))
                    net_331 -= abs(bak)
                self._kapatilan_hesaplar.add(kod)
        for k in list(self._yeni.keys()):
            if ortak.kod3(k) in ("131", "331"):
                bak = self._canli_net.get(k, 0.0)
                if abs(bak) <= TOLERANS:
                    continue
                if ortak.kod3(k) == "131":
                    if bak > 0:
                        sat.append(self._satir(k, alacak=abs(bak)))
                        net_131 += abs(bak)
                    else:
                        sat.append(self._satir(k, borc=abs(bak)))
                        net_131 -= abs(bak)
                else:
                    if bak < 0:
                        sat.append(self._satir(k, borc=abs(bak)))
                        net_331 += abs(bak)
                    else:
                        sat.append(self._satir(k, alacak=abs(bak)))
                        net_331 -= abs(bak)
                self._kapatilan_hesaplar.add(k)
        if not sat:
            return
        fark = round(net_131 - net_331, 2)
        if fark > TOLERANS:
            hedef = self.hesap_coz("336")
            sat.append(self._satir(hedef, borc=fark))
            aciklama = f"131 ve 331 karsilikli mahsup edildi; kalan {ortak.tr_bicim(fark)} TL {hedef} hesabina aktarilarak ortak cariler sifirlandi."
        elif fark < -TOLERANS:
            kalan = abs(fark)
            hedef = self.hesap_coz("136")
            sat.append(self._satir(hedef, alacak=kalan))
            aciklama = f"131 ve 331 karsilikli mahsup edildi; kalan {ortak.tr_bicim(kalan)} TL {hedef} hesabina aktarilarak ortak cariler sifirlandi."
        else:
            aciklama = "131 ve 331 ortak cari hesaplari birebir mahsup edilerek sifirlandi."
        self._ekle("131/331", "ORTAK CARI HESAPLARI", "Kritik", "131 ve 331 ortak cari bakiyeleri tamamen sifirlandi", "KVK md. 12-13; " + TEBLIG, "Ortulu kazanc / ortulu sermaye riski", aciklama, aciklama, "Ortak cari mutabakat fisi", duzeltme=self._fis("MF", "131 VE 331 ORTAK CARI HESAPLARI KAPATMA VIRMANI", sat))

    def k_ortak_hesaplar(self):
        for k3 in ("131", "136"):
            b = sum(self._canli_net.get(str(r["kod"]), float(r["bakiye"])) for _, r in self.m.satirlar(k3).iterrows())
            if b > 50_000:
                self._ekle(k3, self.m.ad(k3), _risk_tutar("Yüksek", b), "Ortaklardan alacak bakiyesi yüksek", "KVK md. 13", "Örtülü kazanç dağıtımı riski", "Emsal faiz tahakkuku yapın.", f"{k3} bakiyesi {ortak.tr_bicim(b)} TL.", "Ortak cari sözleşmesi")
        b331 = sum(self._canli_net.get(str(r["kod"]), float(r["bakiye"])) for _, r in self.m.satirlar("331").iterrows())
        ozkaynak = -self.m.bak_aralik(500, 599)
        if ozkaynak > 0 and -b331 > ozkaynak > 0:
            self._ekle("331", self.m.ad("331"), "Yüksek", "Ortaklara borçlar öz kaynakları aşıyor", "KVK md. 12", "Örtülü sermaye KKEG riski", "Borç/özkaynak oranını inceleyin.", f"331 alacak {ortak.tr_bicim(-b331)} TL; öz kaynak {ortak.tr_bicim(ozkaynak)} TL.", "Ortak borç sözleşmesi")

    def k_amortisman(self):
        for aralik, karsi, ad in ((range(250, 257), "257", "maddi duran varlık"), (range(260, 268), "268", "maddi olmayan duran varlık"), (range(270, 278), "278", "özel tükenmeye tabi varlık")):
            ana = sum(self.m.bak(str(i)) for i in aralik)
            if ana > 1000 and abs(self.m.bak(karsi)) < TOLERANS:
                self._ekle(karsi, HESAP_ADI.get(karsi, karsi), "Yüksek", f"Tamamlayıcı hesap eksik: {karsi} yok", f"VUK md. 313; {TEBLIG}", "Amortisman hatası riski", f"{karsi} hesabını açıp amortisman hesaplayın.", f"{ad.capitalize()} toplamı {ortak.tr_bicim(ana)} TL.", "Amortisman tablosu", duzeltme={"tur": "hesap_ac", "aciklama": "", "satirlar": [], "yeni": [self.hesap_coz(karsi)]})

    def k_reeskont(self):
        for ana, karsi in (("121", "122"), ("221", "222"), ("321", "322"), ("421", "422")):
            if abs(self.m.bak(ana)) > 1000 and abs(self.m.bak(karsi)) < TOLERANS:
                self._ekle(karsi, HESAP_ADI.get(karsi, karsi), "Orta", f"Tamamlayıcı hesap eksik: {karsi} reeskont yok", f"VUK md. 281; {TEBLIG}", "Dönem farkı riski", f"Reeskont hesaplayıp {karsi} hesabına kaydedin.", f"{ana} bakiyesi {ortak.tr_bicim(abs(self.m.bak(ana)))} TL.", "Reeskont cetveli", duzeltme={"tur": "hesap_ac", "aciklama": "", "satirlar": [], "yeni": [self.hesap_coz(karsi)]})

    def k_supheli(self):
        s128, k129 = self.m.bak("128"), -self.m.bak("129")
        if s128 > TOLERANS and k129 < s128 - TOLERANS:
            eksik = s128 - k129
            sat = [self._satir(self.hesap_coz("654"), borc=eksik), self._satir(self.hesap_coz("129"), alacak=eksik)]
            self._ekle("128/129", "ŞÜPHELİ ALACAKLAR", _risk_tutar("Yüksek", eksik), "Şüpheli alacak karşılığı eksik", "VUK md. 323", "Karşılık hatası riski", "VUK 323 şartları varsa karşılık ayırın.", f"Eksik karşılık {ortak.tr_bicim(eksik)} TL.", "İcra takip belgesi", duzeltme=self._fis("MF", "SUPHELI ALACAK KARSILIGI KAYDI", sat))

    def k_stok_maliyet(self):
        if self.m.bak("153") > 1000 and (-self.m.bak("600") > 1000 or -self.m.bak("601") > 1000) and abs(self.m.bak("621")) < TOLERANS:
            self._ekle("621", HESAP_ADI["621"], "Yüksek", "621 satılan ticari mallar maliyeti yok", f"VUK md. 270; {TEBLIG}", "Kâr fazla görünür", "Stok sayımı ile maliyeti 621'e aktarın.", f"153 bakiyesi {ortak.tr_bicim(self.m.bak('153'))} TL.", "Stok sayım tutanağı", duzeltme={"tur": "hesap_ac", "aciklama": "", "satirlar": [], "yeni": [self.hesap_coz("621")]})

    def k_maliyet_hesaplari(self):
        for k3, (yansitma, hedef) in MALIYET_YANSITMA.items():
            for _, r in self.m.satirlar(k3).iterrows():
                kod, ad = str(r["kod"]), r["ad"]
                tutar = self._canli_net.get(kod, float(r["bakiye"]))
                if tutar <= TOLERANS:
                    continue
                k_hedef, k_yans = self.hesap_coz(hedef), self.hesap_coz(yansitma)
                sat = [self._satir(k_hedef, borc=tutar), self._satir(k_yans, alacak=tutar), self._satir(k_yans, borc=tutar), self._satir(kod, alacak=tutar, ad=ad)]
                self._kapatilan_hesaplar.add(kod)
                self._ekle(kod, ad, _risk_tutar("Yüksek", tutar), f"{kod} maliyet hesabı kapanmamış", TEBLIG, "Gelir tablosuna yansımaz", f"{yansitma} üzerinden {hedef} hesabına aktarılır.", f"{kod} bakiyesi {ortak.tr_bicim(tutar)} TL.", "Maliyet dağıtım cetveli", duzeltme=self._fis("MF", f"{kod} MALIYET YANSITMA KAYDI", sat))

    def k_gelir_tablosu_kapanis(self):
        """Maliyet yansitmalarindan sonra 600-689 gelir/gider hesaplarini 690 -> 692 -> 590/591 ile kapatir."""
        sat: list[dict] = []
        net_690 = 0.0
        for _, r in self.m.yapraklar.iterrows():
            kod, k3, ad = str(r["kod"]), r["k3"], r["ad"]
            if k3 not in KAPANMASI_GEREKEN_6 or k3 in ("690", "691", "692"):
                continue
            bak = self._canli_net.get(kod, float(r["bakiye"]))
            if abs(bak) <= TOLERANS:
                continue
            if bak < 0:
                tutar = abs(bak)
                sat.append(self._satir(kod, borc=tutar, ad=ad))
                net_690 -= tutar
            else:
                tutar = abs(bak)
                sat.append(self._satir(kod, alacak=tutar, ad=ad))
                net_690 += tutar
            self._kapatilan_hesaplar.add(kod)
        if not sat:
            return
        k690 = self.hesap_coz("690")
        k692 = self.hesap_coz("692")
        if net_690 < -TOLERANS:
            kar = round(abs(net_690), 2)
            k590 = self.hesap_coz("590")
            sat.extend([
                self._satir(k690, alacak=kar),
                self._satir(k690, borc=kar),
                self._satir(k692, alacak=kar),
                self._satir(k692, borc=kar),
                self._satir(k590, alacak=kar),
            ])
            ozet = f"6 grubu hesaplar kapatildi; {ortak.tr_bicim(kar)} TL donem net kari 590 hesabina aktarildi."
        elif net_690 > TOLERANS:
            zarar = round(abs(net_690), 2)
            k591 = self.hesap_coz("591")
            sat.extend([
                self._satir(k690, borc=zarar),
                self._satir(k690, alacak=zarar),
                self._satir(k692, borc=zarar),
                self._satir(k692, alacak=zarar),
                self._satir(k591, borc=zarar),
            ])
            ozet = f"6 grubu hesaplar kapatildi; {ortak.tr_bicim(zarar)} TL donem net zarari 591 hesabina aktarildi."
        else:
            ozet = "6 grubu gelir ve gider hesaplari basabas olarak 690 hesabinda kapatildi."
        self._ekle("600-689", "GELIR TABLOSU HESAPLARI", "Yüksek", "Donem sonu 6 grubu gelir/gider hesaplarinin 690/692/590 kapanisi", TEBLIG, "Gelir tablosu kapanis kaydi eksik", ozet, ozet, "Donem sonu kapanis fisi", duzeltme=self._fis("MF", "DONEM SONU GELIR TABLOSU KAPANIS KAYDI", sat))

    def k_kkeg(self):
        b689 = self.m.bak("689")
        if b689 > 1000 and abs(self.m.bak("950")) < TOLERANS and abs(self.m.bak("951")) < TOLERANS:
            sat = [self._satir(self.hesap_coz("950"), borc=b689), self._satir(self.hesap_coz("951"), alacak=b689)]
            self._ekle("689", self.m.ad("689"), "Orta", "689 giderleri için KKEG nazım takibi yok", "KVK md. 11", "Vergi ziyaı riski", "KKEG tutarlarını 950/951 nazım hesapta izleyin.", f"689 bakiyesi {ortak.tr_bicim(b689)} TL.", "Ceza fişleri", duzeltme=self._fis("MF", "KKEG NAZIM HESAP KAYDI", sat))

    def k_doviz(self):
        desen = re.compile(r"\b(usd|eur|euro|gbp|dolar|doviz|chf)\b|[\$€£]")
        kur_farki = abs(self.m.bak("646")) + abs(self.m.bak("656"))
        for _, r in self.m.yapraklar.iterrows():
            if r["grup"] in "134" and desen.search(ortak.norm_ad(r["ad"])) and abs(r["bakiye"]) > 1000 and kur_farki < TOLERANS:
                self._ekle(r["kod"], r["ad"], "Yüksek", "Dövizli hesapta kur değerlemesi yapılmamış", "VUK md. 280", "Dönem kârı hatalı", "TCMB kuru ile değerleme yapıp 646 ve 656 kaydedin.", f"Bakiye {ortak.tr_bicim(r['bakiye'])} TL.", "TCMB kur listesi")

    def k_nazim(self):
        n = float(self.m.yapraklar[self.m.yapraklar["grup"] == "9"]["bakiye"].sum())
        if abs(n) > TOLERANS:
            self._ekle("9xx", "NAZIM HESAPLAR", "Orta", "Nazım hesaplar denkleşmiyor", TEBLIG, "Bilgi amaçlı", "Karşılık kayıtlarını kontrol edin.", f"9 grubu net bakiye {ortak.tr_bicim(n)} TL.", "Teminat belgeleri")

    def k_otokontrol(self):
        """1-999 tüm hesap planı genelinde hâlâ ters bakiyesi kalan herhangi bir hesap varsa yakalar ve sıfırlar."""
        for kod, net in list(self._canli_net.items()):
            k3 = ortak.kod3(kod)
            if k3 in KORUMALI_HESAPLAR or abs(net) <= TOLERANS:
                continue
            yon = dogal_yon(k3)
            if yon == "B" and net < -TOLERANS:
                tutar = abs(net)
                if k3 in ("150", "152", "153"):
                    karsi_kod, karsi_ad = self._grup_ici_ana_hesap(k3, kod, "B")
                    sat = [self._satir(karsi_kod, borc=tutar, ad=karsi_ad), self._satir(kod, alacak=tutar)]
                else:
                    karsi_kod, karsi_ad = self.mizan_ici_en_uygun_hesap(kod, self._ad_bul(kod), net)
                    sat = [self._satir(kod, borc=tutar), self._satir(karsi_kod, alacak=tutar, ad=karsi_ad)]
                self._kapatilan_hesaplar.add(kod)
                self._ekle(kod, self._ad_bul(kod), "Kritik", f"Otokontrol: {kod} ters bakiyesi sıfırlandı", TEBLIG, "Aktif hesap alacak bakiyesi veremez", f"Kalan {ortak.tr_bicim(tutar)} TL {karsi_kod} hesabına aktarıldı.", f"{kod} net alacak bakiye sıfırlandı.", "Otokontrol mahsup kaydı", duzeltme=self._fis("MF", f"{kod} TERS BAKIYE {karsi_kod} VIRMANI", sat))
            elif yon == "A" and net > TOLERANS:
                tutar = abs(net)
                karsi_kod, karsi_ad = self.mizan_ici_en_uygun_hesap(kod, self._ad_bul(kod), net)
                sat = [self._satir(karsi_kod, borc=tutar, ad=karsi_ad), self._satir(kod, alacak=tutar)]
                self._kapatilan_hesaplar.add(kod)
                self._ekle(kod, self._ad_bul(kod), "Kritik", f"Otokontrol: {kod} ters bakiyesi sıfırlandı", TEBLIG, "Pasif hesap borç bakiyesi veremez", f"Kalan {ortak.tr_bicim(tutar)} TL {karsi_kod} hesabına aktarıldı.", f"{kod} net borç bakiye sıfırlandı.", "Otokontrol mahsup kaydı", duzeltme=self._fis("MF", f"{kod} TERS BAKIYE {karsi_kod} VIRMANI", sat))


_SISTEM = (
    "Sen Türkiye'de çalışan deneyimli bir mali müşavir ve vergi denetçisisin. Tek Düzen Hesap Planı, VUK, KVK, KDVK ve "
    "KURGAN kriterlerine göre mizan satırlarını denetlersin. Yalnızca gerçekten sorunlu/riskli satırlar için bulgu üret. "
    "Cevabı SADECE JSON dizi olarak ver; her öğe şu anahtarlara sahip olsun: "
    "hesap_kodu, hesap_adi, risk (Kritik|Yüksek|Orta|Düşük), bulgu, dayanak, ceza_turu, cozum, detay, belge_turu. "
    "Sorun yoksa [] döndür."
)


def ai_denetim(m: Mizan, ayar: dict, kural_metni: str = "", baglam_fn=None, ilerleme=None) -> tuple[list[dict], list[str]]:
    bulgular, hatalar, df, paketler = [], [], m.yapraklar, []
    for g in sorted(df["grup"].unique()):
        satirlar = df[df["grup"] == g]
        for i in range(0, len(satirlar), 120):
            paketler.append((g, satirlar.iloc[i : i + 120]))
    for n, (g, parca) in enumerate(paketler, 1):
        if ilerleme:
            ilerleme(n / max(len(paketler), 1), f"AI: {g} no'lu grup ({n}/{len(paketler)})")
        satir_metni = "\n".join(f"{r.kod} | {r.ad} | B:{ortak.tr_bicim(r.borc)} | A:{ortak.tr_bicim(r.alacak)} | Bakiye:{ortak.tr_bicim(abs(r.bakiye))} {'B' if r.bakiye >= 0 else 'A'}" for r in parca.itertuples())
        baglam = baglam_fn(f"{g} no'lu hesap grubu mizan denetimi") if baglam_fn else ""
        kullanici = f"[KURALLAR]\n{kural_metni or '(yok)'}\n\n[MEVZUAT]\n{baglam or '(yok)'}\n\n[MİZAN]\n{satir_metni}"
        try:
            yanit = llm_client.sohbet(ayar, _SISTEM, kullanici)
        except llm_client.AIHata as e:
            hatalar.append(f"{g} no'lu grup: {str(e)[:160]}")
            break
        veri = llm_client.json_ayikla(yanit)
        if not isinstance(veri, list):
            hatalar.append(f"{g} no'lu grup: AI yanıtı çözümlenemedi.")
            continue
        for o in veri:
            if isinstance(o, dict) and o.get("hesap_kodu"):
                bulgular.append(o)
    return bulgular, hatalar


def ai_bulgulari_birlestir(df: pd.DataFrame, ai_liste: list[dict]) -> pd.DataFrame:
    mevcut = {(str(r["Hesap Kodu"]), str(r["Bulgu"])[:25].lower()) for _, r in df.iterrows()}
    sira = int(df["Bulgu No"].max()) if not df.empty else 0
    yeni = []
    for o in ai_liste:
        risk = o.get("risk", "Orta") if o.get("risk") in RISKLER else "Orta"
        anahtar = (str(o.get("hesap_kodu")), str(o.get("bulgu", ""))[:25].lower())
        if anahtar in mevcut:
            continue
        mevcut.add(anahtar)
        sira += 1
        yeni.append({
            "Bulgu No": sira, "Hesap Kodu": str(o.get("hesap_kodu")), "Hesap Adı": o.get("hesap_adi", ""),
            "Risk Seviyesi": risk, "Bulgu": o.get("bulgu", ""), "VUK/Tek Düzen Dayanağı": o.get("dayanak", ""),
            "Olası Ceza Türü": o.get("ceza_turu", ""), "Denetmen Çözüm Kararı": o.get("cozum", ""),
            "Detay Açıklama": o.get("detay", ""), "Belge Türü": o.get("belge_turu", ""), "Kaynak": "AI",
        })
    return pd.concat([df, pd.DataFrame(yeni, columns=BULGU_SUTUNLARI)], ignore_index=True) if yeni else df


def risk_skoru(df: pd.DataFrame) -> float:
    return 0.0 if df.empty else float(min(100, sum(RISK_PUAN.get(r, 1) for r in df["Risk Seviyesi"])))


def denetle(m: Mizan, ayar: dict | None = None, donem_sonu: str = "") -> tuple[pd.DataFrame, dict, Motor]:
    motor = Motor(m, ayar, donem_sonu)
    df, duzeltmeler = motor.calistir()
    return df, duzeltmeler, motor


def mizan_hiyerarsi_ve_simulasyon(m: Mizan, bulgu_df: pd.DataFrame, duzeltmeler: dict, yeni_hesaplar: dict) -> pd.DataFrame:
    satir_haritasi: dict[str, dict] = {}
    for _, r in m.df.iterrows():
        kod = str(r["kod"])
        satir_haritasi[kod] = {"kod": kod, "ad": str(r["ad"]), "borc": float(r["borc"]), "alacak": float(r["alacak"]), "yeni_mi": False}
    for kod, ad in (yeni_hesaplar or {}).items():
        if kod not in satir_haritasi:
            satir_haritasi[kod] = {"kod": kod, "ad": ad, "borc": 0.0, "alacak": 0.0, "yeni_mi": True}
            parcalar = kod.split(".")
            for i in range(1, len(parcalar)):
                ust = ".".join(parcalar[:i])
                if ust not in satir_haritasi:
                    satir_haritasi[ust] = {"kod": ust, "ad": HESAP_ADI.get(ortak.kod3(ust), f"{ust} GRUP"), "borc": 0.0, "alacak": 0.0, "yeni_mi": True}
    tum_kodlar = set(satir_haritasi.keys())
    ust_kodlar = set()
    for k in tum_kodlar:
        if k in ("1", "2", "3", "4", "5", "6", "7", "8", "9") or (len(k) == 2 and k.isdigit()):
            ust_kodlar.add(k)
        for i, ch in enumerate(k):
            if i > 0 and ch in ".-":
                ust_kodlar.add(k[:i])
    sim_borc = {k: v["borc"] for k, v in satir_haritasi.items()}
    sim_alacak = {k: v["alacak"] for k, v in satir_haritasi.items()}
    aktif_bulgular = set(bulgu_df["Bulgu No"].tolist()) if not bulgu_df.empty else set()
    for b_no, d in (duzeltmeler or {}).items():
        if b_no not in aktif_bulgular:
            continue
        for s in d.get("satirlar", []):
            k = str(s["kod"])
            if k in sim_borc:
                sim_borc[k] += float(s.get("borc", 0.0))
                sim_alacak[k] += float(s.get("alacak", 0.0))
    yaprak_kodlar = [k for k in tum_kodlar if k not in ust_kodlar]
    for k in ust_kodlar:
        if k in ("1", "2", "3", "4", "5", "6", "7", "8", "9") or (len(k) == 2 and k.isdigit()):
            altlar = [y for y in yaprak_kodlar if ortak.kod3(y).startswith(k)]
        else:
            altlar = [y for y in yaprak_kodlar if y.startswith(k + ".") or y.startswith(k + "-")]
        if altlar:
            sim_borc[k] = sum(sim_borc[y] for y in altlar)
            sim_alacak[k] = sum(sim_alacak[y] for y in altlar)
    hesap_bulgulari: dict[str, list[dict]] = {}
    if not bulgu_df.empty:
        for _, r in bulgu_df.iterrows():
            for parca in str(r["Hesap Kodu"]).split("/"):
                hesap_bulgulari.setdefault(parca.strip(), []).append(r.to_dict())
    seviye_oncelik = {"Kritik": 4, "Y?ksek": 3, "Orta": 2, "D???k": 1}
    sonuc_satirlar = []
    for kod in sorted(tum_kodlar, key=lambda x: (ortak.kod3(x), len(x), x)):
        bilgi = satir_haritasi[kod]
        k3 = ortak.kod3(kod)
        seviye = 0 if len(k3) < 3 else (1 if kod == k3 else kod.count(".") + kod.count("-") + 1)
        girinti = " " * max(0, seviye - 1)
        tip = "Ana Grup" if len(k3) < 3 else ("Ana Hesap" if kod in ust_kodlar else "Muavin/Detay")
        m_borc, m_alacak = round(bilgi["borc"], 2), round(bilgi["alacak"], 2)
        m_net = round(m_borc - m_alacak, 2)
        y_borc, y_alacak = round(sim_borc[kod], 2), round(sim_alacak[kod], 2)
        y_net = round(y_borc - y_alacak, 2)
        ilgili_bulgular = hesap_bulgulari.get(kod, [])
        if not ilgili_bulgular and kod == k3:
            ilgili_bulgular = hesap_bulgulari.get(k3, [])
        hiyerarsi_hatasi = ""
        if kod in ust_kodlar and len(k3) == 3:
            altlar_h = [y for y in yaprak_kodlar if y.startswith(kod + ".") or y.startswith(kod + "-")]
            if altlar_h:
                alt_net = round(sum(satir_haritasi[y]["borc"] - satir_haritasi[y]["alacak"] for y in altlar_h), 2)
                if abs(m_net - alt_net) >= 1.0:
                    hiyerarsi_hatasi = f"Hiyerar?i hatas?: Ana hesap ({ortak.tr_bicim(m_net)}) alt hesap toplam?na ({ortak.tr_bicim(alt_net)}) e?it de?il!"
        yon = dogal_yon(kod if (kod.isdigit() and len(kod) in (1, 2)) else k3)
        sonrasi_ters_uyari = ""
        if yon == "B" and y_net < -TOLERANS:
            sonrasi_ters_uyari = f"D?zeltme sonras? h?l? {ortak.tr_bicim(abs(y_net))} TL ALACAK (ters) bakiye kal?yor!"
        elif yon == "A" and y_net > TOLERANS:
            sonrasi_ters_uyari = f"D?zeltme sonras? h?l? {ortak.tr_bicim(abs(y_net))} TL BOR? (ters) bakiye kal?yor!"
        en_yuksek_risk = "Uygun"
        aciklamalar = []
        if bilgi["yeni_mi"]:
            en_yuksek_risk = "Yeni Hesap"
            aciklamalar.append("D?zeltme kayd? i?in TDHP uyumlu yeni hesap a??ld?.")
        if hiyerarsi_hatasi:
            en_yuksek_risk = "Kritik"
            aciklamalar.append(hiyerarsi_hatasi)
        if sonrasi_ters_uyari:
            en_yuksek_risk = "Kritik"
            aciklamalar.append(sonrasi_ters_uyari)
        for b in ilgili_bulgular:
            r_sev = b.get("Risk Seviyesi", "Orta")
            if seviye_oncelik.get(r_sev, 0) > seviye_oncelik.get(en_yuksek_risk, 0):
                en_yuksek_risk = r_sev
            aciklamalar.append(f"[{r_sev}] {b.get('Bulgu', '')} -> {b.get('Denetmen ??z?m Karar?', '')}")
        dogal_metin = "Borç" if yon == "B" else ("Alacak" if yon == "A" else "?ift Y?nl?")
        sonuc_satirlar.append({
            "Seviye": tip, "Hesap Kodu": f"{girinti}{kod}", "Hesap Adı": bilgi["ad"],
            "TDHP Doğal Yön": dogal_metin, "Denetim Durumu": en_yuksek_risk,
            "Mevcut Borç": m_borc, "Mevcut Alacak": m_alacak, "Mevcut Bakiye": abs(m_net),
            "Mevcut Yön": "B" if m_net > 0.005 else ("A" if m_net < -0.005 else "-"),
            "Düzeltme Sonrası Borç": y_borc, "Düzeltme Sonrası Alacak": y_alacak,
            "Düzeltme Sonrası Bakiye": abs(y_net),
            "Düzeltme Sonrası Yön": "B" if y_net > 0.005 else ("A" if y_net < -0.005 else "-"),
            "Düzeltme Gerekçesi & İşleyiş Notu": " | ".join(dict.fromkeys(aciklamalar)) if aciklamalar else "TDHP i?leyi?ine uygun",
        })
    return pd.DataFrame(sonuc_satirlar)




def ajan_tam_uygunluk_denetimi(m: Mizan, bulgu_df: pd.DataFrame, duzeltmeler: dict, yeni_hesaplar: dict) -> dict:
    sim_df = mizan_hiyerarsi_ve_simulasyon(m, bulgu_df, duzeltmeler, yeni_hesaplar)
    d = denge_kontrol(m)
    ters_kalan = sim_df[sim_df["Düzeltme Gerekçesi & İşleyiş Notu"].str.contains("ters) bakiye kalıyor", regex=False, na=False)]
    hiyerarsi_hata = sim_df[sim_df["Düzeltme Gerekçesi & İşleyiş Notu"].str.contains("Hiyerarşi hatası", regex=False, na=False)]

    yapraklar = sim_df[sim_df["Seviye"] == "Muavin/Detay"].copy()
    yapraklar["temiz_kod"] = yapraklar["Hesap Kodu"].str.replace(" ", "", regex=False).str.strip()
    yapraklar["k3"] = yapraklar["temiz_kod"].apply(ortak.kod3)
    yapraklar["net"] = yapraklar.apply(
        lambda r: r["Düzeltme Sonrası Bakiye"] if r["Düzeltme Sonrası Yön"] == "B"
        else (-r["Düzeltme Sonrası Bakiye"] if r["Düzeltme Sonrası Yön"] == "A" else 0.0),
        axis=1,
    )

    kdv_kalan = yapraklar[yapraklar["k3"].isin(["191", "391"]) & (yapraklar["net"].abs() > TOLERANS)]
    maliyet_kalan = yapraklar[yapraklar["k3"].isin([str(i) for i in range(710, 790)]) & (yapraklar["net"].abs() > TOLERANS)]
    gelir_kalan = yapraklar[yapraklar["k3"].isin([str(i) for i in range(600, 690)]) & (yapraklar["net"].abs() > TOLERANS)]
    ortak_kalan = yapraklar[yapraklar["k3"].isin(["131", "331"]) & (yapraklar["net"].abs() > TOLERANS)]

    fisli_bulgu_nolari = {k for k, v in duzeltmeler.items() if v.get("satirlar")}
    fissiz_kritik_yuksek = []
    if not bulgu_df.empty:
        for _, r in bulgu_df.iterrows():
            bno = r["Bulgu No"]
            if bno not in fisli_bulgu_nolari and r["Risk Seviyesi"] in ("Kritik", "Yüksek"):
                fissiz_kritik_yuksek.append(f"{r['Hesap Kodu']}: {r['Bulgu']}")

    def grp_sum(kodlar, taraf="borc"):
        alt = yapraklar[yapraklar["k3"].isin(kodlar)]
        return float(alt["net"].sum()) if taraf == "borc" else float(-alt["net"].sum())

    dv = grp_sum([str(i) for i in range(100, 200)], "borc")
    duran = grp_sum([str(i) for i in range(200, 300)], "borc")
    kvb = grp_sum([str(i) for i in range(300, 400)], "alacak")
    uvb = grp_sum([str(i) for i in range(400, 500)], "alacak")
    ozk = grp_sum([str(i) for i in range(500, 600)], "alacak")
    aktif = dv + duran
    cari_oran = round(dv / kvb, 2) if kvb > 0 else 0.0
    kaldirac = round((kvb + uvb) / ozk, 2) if ozk > 0 else 999.0

    tdhp_uygun = (
        len(ters_kalan) == 0
        and len(hiyerarsi_hata) == 0
        and len(kdv_kalan) == 0
        and len(maliyet_kalan) == 0
        and len(gelir_kalan) == 0
        and len(ortak_kalan) == 0
    )
    edefter_uygun = d["dengeli"] and tdhp_uygun and len(fissiz_kritik_yuksek) == 0
    banka_uygun = edefter_uygun and aktif > 0 and ozk > 0 and cari_oran >= 1.20 and kaldirac <= 2.50

    return {
        "toplam_hesap": len(sim_df),
        "ana_hesap_sayisi": int((sim_df["Seviye"].isin(["Ana Grup", "Ana Hesap"])).sum()),
        "detay_hesap_sayisi": len(yapraklar),
        "duzeltilen_fis_sayisi": len(fisli_bulgu_nolari),
        "ters_kalan_sayisi": len(ters_kalan),
        "hiyerarsi_hata_sayisi": len(hiyerarsi_hata),
        "kdv_kalan_sayisi": len(kdv_kalan),
        "maliyet_kalan_sayisi": len(maliyet_kalan),
        "gelir_kalan_sayisi": len(gelir_kalan),
        "fissiz_uyarilar": fissiz_kritik_yuksek,
        "tdhp_uygun": tdhp_uygun,
        "edefter_uygun": edefter_uygun,
        "banka_uygun": banka_uygun,
        "cari_oran": cari_oran,
        "kaldirac": kaldirac,
        "aktif_toplam": aktif,
        "dv": dv,
        "kvb": kvb,
        "ozk": ozk,
    }
