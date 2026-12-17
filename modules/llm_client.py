"""OpenAI uyumlu AI istemcisi (Groq / OpenRouter / Yerel). Hata verirse çağıran kural tabanlı devam eder."""
from __future__ import annotations

import json
import re

import requests


class AIHata(Exception):
    pass


def hazir_mi(ayar: dict) -> bool:
    if not ayar.get("ai_kullan", True):
        return False
    yerel = "localhost" in ayar.get("api_adresi", "") or "127.0.0.1" in ayar.get("api_adresi", "")
    return bool(ayar.get("api_adresi")) and (yerel or bool(ayar.get("api_anahtari")))


def baglanti_test(ayar: dict) -> tuple[bool, str]:
    try:
        r = requests.get(
            ayar["api_adresi"].rstrip("/") + "/models",
            headers={"Authorization": f"Bearer {ayar.get('api_anahtari') or 'x'}"},
            timeout=15,
        )
        if r.status_code == 200:
            return True, "Bağlantı başarılı."
        return False, f"Sunucu yanıtı: {r.status_code} {r.text[:200]}"
    except requests.RequestException as e:
        return False, f"Bağlantı kurulamadı: {e}"


def sohbet(ayar: dict, sistem: str, kullanici: str, json_modu: bool = False, zaman_asimi: int = 120) -> str:
    mesajlar = [{"role": "system", "content": sistem}, {"role": "user", "content": kullanici}]
    try:
        from openai import OpenAI
        istemci = OpenAI(base_url=ayar["api_adresi"], api_key=ayar.get("api_anahtari") or "yerel",
                         timeout=zaman_asimi)
        yanit = istemci.chat.completions.create(
            model=ayar["model"], messages=mesajlar, temperature=float(ayar.get("sicaklik", 0.1)))
        return yanit.choices[0].message.content or ""
    except Exception as e1:  # openai paketi yoksa/başarısızsa HTTP yedeği
        try:
            r = requests.post(
                ayar["api_adresi"].rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {ayar.get('api_anahtari') or 'x'}",
                         "Content-Type": "application/json"},
                json={"model": ayar["model"], "messages": mesajlar,
                      "temperature": float(ayar.get("sicaklik", 0.1))},
                timeout=zaman_asimi,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"] or ""
        except Exception as e2:
            raise AIHata(f"{e1} | {e2}") from e2


def json_ayikla(metin: str):
    """Modelin yanıtından JSON dizi/nesne ayıklar (``` bloklarını ve düşünce metnini tolere eder)."""
    if not metin:
        return None
    metin = re.sub(r"```(?:json)?", "", metin)
    for acan, kapan in (("[", "]"), ("{", "}")):
        i, j = metin.find(acan), metin.rfind(kapan)
        if i != -1 and j > i:
            try:
                return json.loads(metin[i:j + 1])
            except json.JSONDecodeError:
                continue
    return None
