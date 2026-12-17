"""Yerel mevzuat hafızası: numpy tabanlı hash-vektör indeksi (ek bağımlılık gerektirmez)."""
from __future__ import annotations

import hashlib
import io
import json
import re

import numpy as np

from . import db, ortak

BOYUT = 2048
PARCA_UZUNLUK = 900
PARCA_ORTUSME = 120

_INDEKS_NPY = ortak.KLASORLER["mevzuat"] / "indeks.npy"
_META_JSON = ortak.KLASORLER["mevzuat"] / "parcalar.json"


def _tokenlar(metin: str) -> list[str]:
    metin = ortak.luca_ascii(metin).lower()
    kelimeler = re.findall(r"[a-z0-9]+", metin)
    tokenlar = list(kelimeler)
    # kısa ekleri tolere etmek için 5 harfli kök de ekle
    tokenlar += [k[:5] for k in kelimeler if len(k) > 6]
    tokenlar += [f"{a}_{b}" for a, b in zip(kelimeler, kelimeler[1:])]
    return tokenlar


def _vektor(metin: str) -> np.ndarray:
    v = np.zeros(BOYUT, dtype=np.float32)
    for t in _tokenlar(metin):
        h = int(hashlib.md5(t.encode()).hexdigest()[:8], 16)
        v[h % BOYUT] += 1.0
    n = np.linalg.norm(v)
    return v / n if n else v


def _yukle():
    ortak.klasorleri_olustur()
    if _INDEKS_NPY.exists() and _META_JSON.exists():
        try:
            return np.load(_INDEKS_NPY), json.loads(_META_JSON.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError):
            pass
    return np.zeros((0, BOYUT), dtype=np.float32), []


def _kaydet(m: np.ndarray, meta: list) -> None:
    np.save(_INDEKS_NPY, m)
    _META_JSON.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def parcala(metin: str) -> list[str]:
    metin = re.sub(r"[ \t]+", " ", metin or "")
    metin = re.sub(r"\n{3,}", "\n\n", metin).strip()
    if not metin:
        return []
    parcalar, i = [], 0
    while i < len(metin):
        son = min(i + PARCA_UZUNLUK, len(metin))
        if son < len(metin):  # cümle/satır sonunda kes
            kes = max(metin.rfind("\n", i, son), metin.rfind(". ", i, son))
            if kes > i + PARCA_UZUNLUK // 2:
                son = kes + 1
        p = metin[i:son].strip()
        if p:
            parcalar.append(p)
        if son >= len(metin):
            break
        i = max(son - PARCA_ORTUSME, i + 1)
    return parcalar


def metin_ekle(kaynak: str, metin: str, tur: str = "metin") -> int:
    parcalar = parcala(metin)
    if not parcalar:
        return 0
    m, meta = _yukle()
    yeni = np.vstack([_vektor(p) for p in parcalar])
    m = np.vstack([m, yeni]) if len(m) else yeni
    meta += [{"kaynak": kaynak, "metin": p} for p in parcalar]
    _kaydet(m, meta)
    db.mevzuat_ekle(kaynak, tur, len(parcalar))
    return len(parcalar)


def dosyadan_metin(ad: str, icerik: bytes) -> str:
    uzanti = ad.lower().rsplit(".", 1)[-1]
    if uzanti == "pdf":
        from pypdf import PdfReader
        okuyucu = PdfReader(io.BytesIO(icerik))
        return "\n".join((s.extract_text() or "") for s in okuyucu.pages)
    if uzanti in ("html", "htm"):
        from bs4 import BeautifulSoup
        return BeautifulSoup(icerik.decode("utf-8", errors="ignore"), "html.parser").get_text("\n")
    for kodlama in ("utf-8", "cp1254", "latin-1"):
        try:
            return icerik.decode(kodlama)
        except UnicodeDecodeError:
            continue
    return ""


def dosya_ekle(ad: str, icerik: bytes) -> int:
    uzanti = ad.lower().rsplit(".", 1)[-1]
    return metin_ekle(ad, dosyadan_metin(ad, icerik), tur=uzanti)


def ara(sorgu: str, k: int = 4) -> list[dict]:
    m, meta = _yukle()
    if not len(m) or not (sorgu or "").strip():
        return []
    skor = m @ _vektor(sorgu)
    sira = np.argsort(-skor)[:k]
    return [{"kaynak": meta[i]["kaynak"], "metin": meta[i]["metin"], "skor": float(skor[i])}
            for i in sira if skor[i] > 0.05]


def parca_sayisi() -> int:
    return len(_yukle()[1])


def baglam_metni(sorgu: str, k: int = 4) -> str:
    sonuc = ara(sorgu, k)
    return "\n---\n".join(f"[{s['kaynak']}] {s['metin']}" for s in sonuc)
