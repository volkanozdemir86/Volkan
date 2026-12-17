"""Esnek mizan okuma ve temel denge kontrolleri."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

import pandas as pd

from . import ortak

SUTUNLAR = ["kod", "ad", "borc", "alacak", "bakiye"]


@dataclass
class Mizan:
    df: pd.DataFrame                      # tüm geçerli satırlar
    uyarilar: list[str] = field(default_factory=list)
    kodlar: set[str] = field(default_factory=set)

    # --- türetilmiş görünümler -------------------------------------------
    @property
    def yapraklar(self) -> pd.DataFrame:
        """Borç/alacak toplamı çift saymamak için yalnızca alt hesabı olmayan, 3 haneli ve üzeri satırlar."""
        return self.df[self.df["yaprak"] & ~self.df["baslik"]]

    def satirlar(self, k3: str) -> pd.DataFrame:
        y = self.yapraklar
        return y[y["k3"] == k3]

    def var(self, k3: str) -> bool:
        return bool((self.df["k3"] == k3).any())

    def bak(self, k3: str) -> float:
        """Hesabın net bakiyesi (borç +, alacak -)."""
        return float(self.satirlar(k3)["bakiye"].sum())

    def bak_aralik(self, bas: int, son: int) -> float:
        y = self.yapraklar
        mask = y["k3"].apply(lambda k: k.isdigit() and bas <= int(k) <= son)
        return float(y[mask]["bakiye"].sum())

    def ad(self, k3: str) -> str:
        r = self.df[self.df["k3"] == k3]
        if r.empty:
            return ""
        ana = r[r["kod"] == k3]
        return str((ana if not ana.empty else r).iloc[0]["ad"])

    def alt_hesap_stili(self) -> tuple[bool, str, int]:
        """(alt hesap kullanılıyor mu, ayraç, hane sayısı) - mizanın kod yapısı."""
        y = self.yapraklar
        eklu = y[y["ek"] != ""]
        if y.empty or len(eklu) < max(1, len(y) // 3):
            return False, ".", 3
        ayrac = eklu["ek"].str[0].mode().iloc[0]
        hane = int(eklu["ek"].str.len().sub(1).mode().iloc[0])
        return True, ayrac, max(hane, 1)


# ------------------------------------------------------------------ okuma
def _normal(metin) -> str:
    return ortak.luca_ascii(str(metin)).lower()


def _ham_oku(icerik: bytes, ad: str) -> pd.DataFrame:
    uzanti = ad.lower().rsplit(".", 1)[-1]
    if uzanti in ("xlsx", "xlsm", "xls"):
        sayfalar = pd.read_excel(io.BytesIO(icerik), header=None, dtype=str, sheet_name=None)
        for _, sayfa in sayfalar.items():
            if sayfa.dropna(how="all").shape[0] > 3:
                return sayfa
        return next(iter(sayfalar.values()))
    for kodlama in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            metin = icerik.decode(kodlama)
            break
        except UnicodeDecodeError:
            continue
    ilk = metin.splitlines()[0] if metin else ""
    ayrac = max([";", "\t", ","], key=ilk.count)
    return pd.read_csv(io.StringIO(metin), header=None, dtype=str, sep=ayrac, engine="python",
                       on_bad_lines="skip")


def _baslik_satiri(ham: pd.DataFrame) -> int | None:
    for i in range(min(40, len(ham))):
        h = [_normal(x) for x in ham.iloc[i].fillna("")]
        satir = " | ".join(h)
        if "kod" in satir and ("borc" in satir or "alacak" in satir):
            return i
    return None


def _sutun_esle(basliklar: list[str]) -> dict[str, int]:
    harita: dict[str, int] = {}
    for i, h in enumerate(basliklar):
        if "kod" in h and "kod" not in harita and "kdv" not in h:
            harita["kod"] = i
        elif ("hesap adi" in h or "hesap ismi" in h or h in ("ad", "adi", "aciklama", "hesap")) and "ad" not in harita:
            harita["ad"] = i
        elif "borc" in h and "bakiye" in h:
            harita.setdefault("borc_bak", i)
        elif "alacak" in h and "bakiye" in h:
            harita.setdefault("alacak_bak", i)
        elif "borc" in h and "borc" not in harita:
            harita["borc"] = i
        elif "alacak" in h and "alacak" not in harita:
            harita["alacak"] = i
    return harita


_TOPLAM_ADLARI = ("genel toplam", "toplam", "ara toplam", "devir")


def mizan_oku(icerik: bytes, dosya_adi: str) -> Mizan:
    ham = _ham_oku(icerik, dosya_adi)
    uyarilar: list[str] = []
    bas = _baslik_satiri(ham)
    if bas is None:
        uyarilar.append("Başlık satırı bulunamadı; sütunlar sırayla (Kod, Ad, Borç, Alacak, Borç Bak., Alacak Bak.) varsayıldı.")
        harita = {"kod": 0, "ad": 1, "borc": 2, "alacak": 3, "borc_bak": 4, "alacak_bak": 5}
        veri = ham
    else:
        basliklar = [_normal(x) for x in ham.iloc[bas].fillna("")]
        harita = _sutun_esle(basliklar)
        veri = ham.iloc[bas + 1:]
        if bas > 0:
            uyarilar.append(f"Başlık satırı {bas + 1}. satırda bulundu; üstteki satırlar atlandı.")
    if "kod" not in harita:
        raise ValueError("Mizanda 'Hesap Kodu' sütunu bulunamadı.")

    def sutun(anahtar):
        i = harita.get(anahtar)
        return veri.iloc[:, i] if i is not None and i < veri.shape[1] else None

    kod = sutun("kod").map(ortak.kod_temizle)
    ad = sutun("ad").fillna("").astype(str).str.strip() if sutun("ad") is not None else pd.Series("", index=veri.index)
    s_borc, s_alacak = sutun("borc"), sutun("alacak")
    s_bb, s_ab = sutun("borc_bak"), sutun("alacak_bak")
    sifir = pd.Series(0.0, index=veri.index)
    borc = s_borc.map(ortak.tr_sayi) if s_borc is not None else sifir
    alacak = s_alacak.map(ortak.tr_sayi) if s_alacak is not None else sifir
    if s_bb is not None or s_ab is not None:
        bb = s_bb.map(ortak.tr_sayi) if s_bb is not None else sifir
        ab = s_ab.map(ortak.tr_sayi) if s_ab is not None else sifir
        bakiye = bb - ab
    else:
        bakiye = borc - alacak
        uyarilar.append("Bakiye sütunu yok; bakiye = Borç - Alacak olarak hesaplandı.")

    df = pd.DataFrame({"kod": kod.values, "ad": ad.values, "borc": borc.values,
                       "alacak": alacak.values, "bakiye": bakiye.values})
    gecerli = df["kod"].map(ortak.kod_gecerli)
    toplam_mi = df["ad"].map(_normal).isin(_TOPLAM_ADLARI)
    atilan = int((~gecerli).sum() + (gecerli & toplam_mi).sum())
    df = df[gecerli & ~toplam_mi].copy().reset_index(drop=True)
    if atilan:
        uyarilar.append(f"{atilan} satır hesap olmadığı için (toplam/boş/başlık) ayıklandı.")
    if df.empty:
        raise ValueError("Mizanda geçerli hesap satırı bulunamadı.")

    df["k3"] = df["kod"].map(ortak.kod3)
    df["ek"] = df["kod"].map(ortak.kod_ek)
    df["grup"] = df["kod"].map(ortak.ana_grup)
    df["baslik"] = df["k3"].map(lambda k: len(k) < 3)       # 1-2 haneli grup başlıkları
    df = df.drop_duplicates(subset=["kod"], keep="first").reset_index(drop=True)

    kodlar = set(df["kod"])
    ust = set()
    for k in kodlar:
        for i, ch in enumerate(k):
            if i > 0 and ch in ".-":
                ust.add(k[:i])
    df["yaprak"] = ~df["kod"].isin(ust)

    if bool(df["baslik"].any()):
        uyarilar.append("1-2 haneli grup başlığı satırları toplamlara dahil edilmedi.")
    if bool((~df["yaprak"]).any()):
        uyarilar.append(
            "Özet (ör. 120) ve detay (ör. 120.001) satırları birlikte var; çift sayımı önlemek için "
            "yalnızca detay satırları toplamlara dahil edildi.")
    return Mizan(df=df, uyarilar=uyarilar, kodlar=kodlar)


# --------------------------------------------------------------- denge
def denge_kontrol(m: Mizan) -> dict:
    y = m.yapraklar
    borc, alacak = float(y["borc"].sum()), float(y["alacak"].sum())
    borc_bak = float(y[y["bakiye"] > 0]["bakiye"].sum())
    alacak_bak = float(-y[y["bakiye"] < 0]["bakiye"].sum())
    return {
        "borc": borc, "alacak": alacak, "fark": borc - alacak,
        "borc_bakiye": borc_bak, "alacak_bakiye": alacak_bak, "bakiye_fark": borc_bak - alacak_bak,
        "dengeli": abs(borc - alacak) < 1.0 and abs(borc_bak - alacak_bak) < 1.0,
        "net": float(y["bakiye"].sum()),
    }
