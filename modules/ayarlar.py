"""Kalıcı AI/API ayarları (veritabani/ayarlar.json) ve hazır sağlayıcı tanımları."""
from __future__ import annotations

import json

from . import ortak

AYAR_YOLU = ortak.KLASORLER["veritabani"] / "ayarlar.json"

ESKI_GROQ_MODELI = "llama-3.3-70b-versatile"
YENI_GROQ_MODELI = "openai/gpt-oss-120b"

SAGLAYICILAR = {
    "Groq Ücretsiz": {
        "api_adresi": "https://api.groq.com/openai/v1",
        "model": YENI_GROQ_MODELI,
        "not": "API anahtarını https://groq.com üzerinden alın.",
    },
    "OpenRouter": {
        "api_adresi": "https://openrouter.ai/api/v1",
        "model": "openrouter/auto",
        "not": "API anahtarını https://openrouter.ai adresinden alın.",
    },
    "Yerel / LM Studio": {
        "api_adresi": "http://localhost:1234/v1",
        "model": "local-model",
        "not": "LM Studio'da yerel sunucuyu başlatın; anahtar gerekmez.",
    },
}

VARSAYILAN = {
    "saglayici": "Groq Ücretsiz",
    "api_adresi": SAGLAYICILAR["Groq Ücretsiz"]["api_adresi"],
    "api_anahtari": "",
    "model": YENI_GROQ_MODELI,
    "sicaklik": 0.1,
    "ai_kullan": True,
    "kasa_limiti": 5000.0,
}


def yukle() -> dict:
    ayar = dict(VARSAYILAN)
    try:
        if AYAR_YOLU.exists():
            ayar.update(json.loads(AYAR_YOLU.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        pass
    if ayar.get("model") == ESKI_GROQ_MODELI:  # kullanımdan kaldırılan model
        ayar["model"] = YENI_GROQ_MODELI
    return ayar


def kaydet(ayar: dict) -> None:
    ortak.klasorleri_olustur()
    AYAR_YOLU.write_text(json.dumps(ayar, ensure_ascii=False, indent=2), encoding="utf-8")
