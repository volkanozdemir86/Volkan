"""Sürekli öğrenme: kullanıcı düzeltmelerinden kalıcı kural üretimi + anlık mevzuat güncelleme."""
from __future__ import annotations

import pandas as pd

from . import db, rag

BASLIK = "[ZORUNLU ÖĞRENİLMİŞ KURALLAR]"
BULGU_ALANLARI = ["Risk Seviyesi", "Bulgu", "VUK/Tek Düzen Dayanağı", "Olası Ceza Türü",
                  "Denetmen Çözüm Kararı", "Detay Açıklama", "Belge Türü"]
FIS_ALANLARI = ["Hesap Kodu", "Açıklama", "Detay Açıklama", "Belge Türü"]


def degisiklikleri_bul(orijinal: pd.DataFrame, duzenlenmis: pd.DataFrame, anahtar: str,
                       alanlar: list[str], kod_sutunu: str = "Hesap Kodu") -> list[dict]:
    """İki tablo arasındaki hücre farklarını döndürür (aynı satır sırası/anahtar)."""
    sonuc = []
    if orijinal is None or duzenlenmis is None or orijinal.empty or duzenlenmis.empty:
        return sonuc
    o = orijinal.set_index(anahtar)
    d = duzenlenmis.set_index(anahtar)
    for idx in d.index.intersection(o.index):
        for alan in alanlar:
            if alan not in o.columns or alan not in d.columns:
                continue
            eski, yeni = o.at[idx, alan], d.at[idx, alan]
            if isinstance(eski, pd.Series):  # çoğul anahtar
                eski, yeni = eski.iloc[0], yeni.iloc[0]
            if str(eski) != str(yeni):
                sonuc.append({"anahtar": idx, "hesap_kodu": str(o.at[idx, kod_sutunu] if not isinstance(o.at[idx, kod_sutunu], pd.Series) else o.at[idx, kod_sutunu].iloc[0]),
                              "alan": alan, "eski": str(eski), "yeni": str(yeni)})
    return sonuc


def kural_metni(hesap_kodu: str, alan: str, eski: str, yeni: str) -> str:
    return (f"ZORUNLU KURAL: {hesap_kodu} hesabı için '{alan}' alanı '{eski}' yerine "
            f"'{yeni}' olarak üretilmelidir.")


def kaydet(degisiklikler: list[dict], kaynak: str) -> int:
    for d in degisiklikler:
        db.kural_ekle(kaynak, d["hesap_kodu"], d["alan"], d["eski"], d["yeni"],
                      kural_metni(d["hesap_kodu"], d["alan"], d["eski"], d["yeni"]))
    return len(degisiklikler)


def prompt_metni() -> str:
    k = db.kurallar()
    if k.empty:
        return ""
    return "\n".join(f"- {r.kural_metni}" for r in k.itertuples())


def kurallari_uygula(df: pd.DataFrame, kaynak: str, kod_sutunu: str = "Hesap Kodu") -> tuple[pd.DataFrame, int]:
    """Öğrenilmiş kuralları (bulgu veya fiş tablosuna) otomatik uygular. (yeni tablo, uygulanan sayısı)"""
    k = db.kurallar()
    if k.empty or df.empty:
        return df, 0
    k = k[k["kaynak"] == kaynak].sort_values("id")
    df = df.copy()
    sayi = 0
    for r in k.itertuples():
        if r.alan not in df.columns:
            continue
        maske = (df[kod_sutunu].astype(str) == r.hesap_kodu) & (df[r.alan].astype(str) == r.eski_deger)
        if maske.any():
            df.loc[maske, r.alan] = r.yeni_deger
            sayi += int(maske.sum())
    return df, sayi


# ---------------------------------------------------------------- mevzuat
def mevzuat_metin_ekle(ad: str, metin: str) -> int:
    return rag.metin_ekle(ad or "Manuel metin", metin, tur="metin")


def mevzuat_dosya_ekle(ad: str, icerik: bytes) -> int:
    return rag.dosya_ekle(ad, icerik)
