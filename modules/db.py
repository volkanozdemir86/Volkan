"""SQLite veritabanı: öğrenilen kurallar, denetim geçmişi, mevzuat doküman meta verisi."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import pandas as pd

from . import ortak

DB_YOLU = ortak.KLASORLER["veritabani"] / "denetim.db"

_SEMA = """
CREATE TABLE IF NOT EXISTS ogrenilen_kurallar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kaynak TEXT,
    hesap_kodu TEXT,
    alan TEXT,
    eski_deger TEXT,
    yeni_deger TEXT,
    kural_metni TEXT,
    olusturma TEXT
);
CREATE TABLE IF NOT EXISTS denetim_gecmisi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mukellef TEXT,
    donem TEXT,
    dosya_adi TEXT,
    risk_skoru REAL,
    bulgu_sayisi INTEGER,
    sonuc_json TEXT,
    olusturma TEXT
);
CREATE TABLE IF NOT EXISTS mevzuat_dokumanlari (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT,
    tur TEXT,
    parca_sayisi INTEGER,
    olusturma TEXT
);
"""


@contextmanager
def baglan():
    ortak.klasorleri_olustur()
    con = sqlite3.connect(DB_YOLU)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


_BEKLENEN = {
    "ogrenilen_kurallar": ["id", "kaynak", "hesap_kodu", "alan", "eski_deger", "yeni_deger", "kural_metni", "olusturma"],
    "denetim_gecmisi": ["id", "mukellef", "donem", "dosya_adi", "risk_skoru", "bulgu_sayisi", "sonuc_json", "olusturma"],
    "mevzuat_dokumanlari": ["id", "ad", "tur", "parca_sayisi", "olusturma"],
}


def _sema_uyumla(con) -> None:
    """Eski sürümden kalan farklı yapılı tabloyu yedekleyip (…_eski_*) yenisini kurar; ortak sütunları taşır."""
    damga = datetime.now().strftime("%Y%m%d%H%M%S")
    for tablo, beklenen in _BEKLENEN.items():
        mevcut = [r["name"] for r in con.execute(f"PRAGMA table_info({tablo})")]
        if not mevcut or set(beklenen) <= set(mevcut):
            continue
        yedek = f"{tablo}_eski_{damga}"
        con.execute(f"ALTER TABLE {tablo} RENAME TO {yedek}")
        con.executescript(_SEMA)  # yeni tabloyu oluştur
        ortak_sutun = [c for c in beklenen if c in mevcut and c != "id"]
        if ortak_sutun:
            kolonlar = ",".join(ortak_sutun)
            con.execute(f"INSERT INTO {tablo}({kolonlar}) SELECT {kolonlar} FROM {yedek}")


def baslat() -> None:
    with baglan() as con:
        _sema_uyumla(con)
        con.executescript(_SEMA)


def _simdi() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ----------------------------------------------------------------- kurallar
def kural_ekle(kaynak, hesap_kodu, alan, eski, yeni, metin) -> int:
    with baglan() as con:
        cur = con.execute(
            "INSERT INTO ogrenilen_kurallar(kaynak,hesap_kodu,alan,eski_deger,yeni_deger,kural_metni,olusturma)"
            " VALUES (?,?,?,?,?,?,?)",
            (kaynak, str(hesap_kodu), alan, str(eski), str(yeni), metin, _simdi()),
        )
        return cur.lastrowid


def kurallar() -> pd.DataFrame:
    with baglan() as con:
        return pd.read_sql_query("SELECT * FROM ogrenilen_kurallar ORDER BY id DESC", con)


def kural_sil(kural_id: int) -> None:
    with baglan() as con:
        con.execute("DELETE FROM ogrenilen_kurallar WHERE id=?", (int(kural_id),))


# ------------------------------------------------------------------ geçmiş
def gecmis_ekle(mukellef, donem, dosya_adi, risk_skoru, bulgu_df: pd.DataFrame) -> int:
    veri = bulgu_df.drop(columns=[c for c in bulgu_df.columns if c.startswith("_")], errors="ignore")
    with baglan() as con:
        cur = con.execute(
            "INSERT INTO denetim_gecmisi(mukellef,donem,dosya_adi,risk_skoru,bulgu_sayisi,sonuc_json,olusturma)"
            " VALUES (?,?,?,?,?,?,?)",
            (mukellef, donem, dosya_adi, float(risk_skoru), len(veri),
             veri.to_json(orient="records", force_ascii=False), _simdi()),
        )
        return cur.lastrowid


def gecmis() -> pd.DataFrame:
    with baglan() as con:
        return pd.read_sql_query(
            "SELECT id,mukellef,donem,dosya_adi,risk_skoru,bulgu_sayisi,olusturma "
            "FROM denetim_gecmisi ORDER BY id DESC", con)


def gecmis_detay(kayit_id: int) -> pd.DataFrame:
    with baglan() as con:
        r = con.execute("SELECT sonuc_json FROM denetim_gecmisi WHERE id=?", (int(kayit_id),)).fetchone()
    if not r:
        return pd.DataFrame()
    return pd.DataFrame(json.loads(r["sonuc_json"]))


def gecmis_sil(kayit_id: int) -> None:
    with baglan() as con:
        con.execute("DELETE FROM denetim_gecmisi WHERE id=?", (int(kayit_id),))


# ------------------------------------------------------------------ mevzuat
def mevzuat_ekle(ad, tur, parca_sayisi) -> None:
    with baglan() as con:
        con.execute("INSERT INTO mevzuat_dokumanlari(ad,tur,parca_sayisi,olusturma) VALUES (?,?,?,?)",
                    (ad, tur, int(parca_sayisi), _simdi()))


def mevzuat_listesi() -> pd.DataFrame:
    with baglan() as con:
        return pd.read_sql_query("SELECT * FROM mevzuat_dokumanlari ORDER BY id DESC", con)


def sayaclar() -> dict:
    with baglan() as con:
        return {
            "denetim": con.execute("SELECT COUNT(*) FROM denetim_gecmisi").fetchone()[0],
            "bulgu": con.execute("SELECT COALESCE(SUM(bulgu_sayisi),0) FROM denetim_gecmisi").fetchone()[0],
            "kural": con.execute("SELECT COUNT(*) FROM ogrenilen_kurallar").fetchone()[0],
            "mevzuat": con.execute("SELECT COUNT(*) FROM mevzuat_dokumanlari").fetchone()[0],
        }
