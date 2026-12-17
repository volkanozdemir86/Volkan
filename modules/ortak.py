"""Ortak yardımcılar: yol çözümü, Türkçe sayı biçimi, hesap kodu işlemleri, Luca ASCII dönüşümü."""
from __future__ import annotations

import math
import re
from pathlib import Path

# Çalışma alanı: bu dosyanın iki üst klasörü (D:\YapayZeka). Klasör taşınsa da çalışır.
KOK = Path(__file__).resolve().parent.parent

KLASORLER = {
    "veritabani": KOK / "veritabani",
    "mevzuat": KOK / "mevzuat_hafizasi",
    "ciktilar": KOK / "ciktilar",
    "sablonlar": KOK / "sablonlar",
    "cache": KOK / ".cache",
    "tmp": KOK / ".tmp",
}


def yol(*parcalar: str) -> Path:
    return KOK.joinpath(*parcalar)


def klasorleri_olustur() -> None:
    for p in KLASORLER.values():
        p.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------------------- sayılar
_TR_BINLIK = re.compile(r"^\d{1,3}(\.\d{3})+$")


def tr_sayi(deger) -> float:
    """'1.234,56', '(500,00)', '-', '', 12.5, None -> float. Çözülemeyen değer 0.0 olur."""
    if deger is None:
        return 0.0
    if isinstance(deger, (int, float)):
        if isinstance(deger, float) and math.isnan(deger):
            return 0.0
        return float(deger)
    s = str(deger).strip().replace("\xa0", "").replace(" ", "")
    s = s.replace("₺", "").replace("TL", "").replace("tl", "")
    if s in ("", "-", "--", "—", "nan", "NaN", "None"):
        return 0.0
    negatif = False
    if s.startswith("(") and s.endswith(")"):
        negatif, s = True, s[1:-1]
    if s.endswith("-"):  # 500,00-
        negatif, s = True, s[:-1]
    if s.startswith("-"):
        negatif, s = not negatif, s[1:]
    if "," in s and "." in s:
        # son ayraç ondalıktır
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    elif "." in s:
        if _TR_BINLIK.match(s):
            s = s.replace(".", "")
    try:
        v = float(s)
    except ValueError:
        return 0.0
    return -v if negatif else v


def tr_bicim(x: float, ondalik: int = 2) -> str:
    """1234.5 -> '1.234,50'"""
    try:
        s = f"{float(x):,.{ondalik}f}"
    except (TypeError, ValueError):
        return str(x)
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------- hesap kodları
_KOD_RE = re.compile(r"^\d{1,3}([.\-]\w+)*$|^\d/[A-Za-z]$|^\d{1,3}/[A-Za-z]([.\-]\w+)*$")


def kod_temizle(kod) -> str:
    if kod is None:
        return ""
    if isinstance(kod, float):
        if math.isnan(kod):
            return ""
        if kod == int(kod):
            return str(int(kod))
    s = str(kod).strip().replace("\xa0", "").replace(" ", "")
    s = s.replace("\u2013", "-")
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return s


def kod_gecerli(kod: str) -> bool:
    return bool(kod) and bool(_KOD_RE.match(kod))


def ana_grup(kod: str) -> str:
    return kod[:1] if kod and kod[0].isdigit() else ""


def kod3(kod: str) -> str:
    """İlk 3 hane (120.001 -> 120). '7/A' için '7/A' döner."""
    m = re.match(r"^(\d{1,3})", kod or "")
    return m.group(1) if m else ""


def kod_ek(kod: str) -> str:
    """120.001 -> '.001'  (ek kısım, ayraç dahil). Ek yoksa ''."""
    k3 = kod3(kod)
    return (kod or "")[len(k3):]


# ------------------------------------------------------------------ Luca ASCII
_TR_ASCII = str.maketrans(
    {
        "ç": "c", "Ç": "C", "ğ": "g", "Ğ": "G", "ı": "i", "İ": "I",
        "ö": "o", "Ö": "O", "ş": "s", "Ş": "S", "ü": "u", "Ü": "U",
    }
)


def luca_ascii(metin: str) -> str:
    """Luca'nın sorunsuz okuduğu ASCII, büyük harfli metin."""
    s = (metin or "").translate(_TR_ASCII)
    s = re.sub(r"[;\"\r\n\t]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.upper()


def norm_ad(metin: str) -> str:
    return luca_ascii(metin).lower()
