#!/usr/bin/env python3
"""
02 – Doklasifikuje ulice pomocí LLM (OpenRouter).

Ulice, které mají na Wikidatech P138 s člověkem, dostanou kategorii "osoba"
automaticky. Zbytek se klasifikuje po dávkách přes LLM do pevné taxonomie.

Průběh se ukládá po každé dávce do data/klasifikace.json,
skript jde kdykoli přerušit a pustit znovu (naváže, kde skončil).

Použití:
    export OPENROUTER_API_KEY=sk-or-...
    python 02_klasifikuj_llm.py
"""

import json
import os
import sys
import time
import requests

from common import DATA_DIR, llm_answers, read_json, street_value, write_json

BATCH = 25
IN_FILE = DATA_DIR / "ulice_wikidata.json"
OUT_FILE = DATA_DIR / "klasifikace.json"

KATEGORIE = [
    "osoba",            # historicky doložená osoba (Jungmannova, Seifertova)
    "skupina",          # rodina nebo skupina historicky doložených lidí
    "postava",          # bájná nebo literární postava
    "svaty_cirkev",     # světci, církevní pojmy (Anenská, Dušní, U Anděla)
    "obec_cz",          # česká obec či město (Kolínská, Benešovská)
    "geografie_cz",     # české hory, řeky, kraje (Šumavská, Vltavská)
    "zahranici",        # cizí města, země, regiony (Pařížská, Norská)
    "rostlina",         # (Šeříková, Lipová, Pomněnková)
    "houba",            # (Čirůvková, Křemenáčová, Pečárková)
    "zvire",            # (Sokolí, Jelení, Poštolčí)
    "remeslo_profese",  # řemesla a profese (Provaznická, Platnéřská)
    "udalost_datum",    # události a data (5. května, Pražského povstání)
    "mistni_nazev",     # pomístní názvy (Na Babě, Na Bojišti, Pohořelec)
    "vlastnost",        # vzhled, poloha, charakter (Krátká, Šikmá, Polední)
    "ostatni",
]

PROMPT = """Jsi expert na pražskou toponymii. Dostaneš seznam názvů pražských ulic s číselnými id.
Ke každé urči kategorii původu názvu. Povolené kategorie (použij přesně tyto kódy):

{kategorie}

Odpověz POUZE validním JSON polem objektů, bez markdownu a bez komentáře:
[{{"id": 1, "kategorie": "...", "vysvetleni": "max 8 slov, po kom/čem"}}]
Vrať právě jednu odpověď pro každé id, hodnotu id zachovej.

Pokud si nejsi jistý, zvol nejpravděpodobnější kategorii. U kategorie "osoba"
uveď do vysvětlení celé jméno osoby, pokud ho znáš.

Ulice:
{ulice}"""


def main() -> None:
    if not IN_FILE.exists():
        sys.exit("Chybí data/ulice_wikidata.json. Spusť 01_stahni_wikidata.py.")

    ulice = read_json(IN_FILE)
    hotovo = read_json(OUT_FILE) if OUT_FILE.exists() else {}
    puvodni_pocet = len(hotovo)

    for u in ulice:
        if u["po_je_clovek"] and street_value(hotovo, u) is None:
            hotovo[u["nazev"]] = {
                "kategorie": "osoba",
                "vysvetleni": u["po_nazev"] or "",
                "zdroj": "wikidata",
            }

    if len(hotovo) != puvodni_pocet or not OUT_FILE.exists():
        write_json(OUT_FILE, hotovo)

    zbyva = list(dict.fromkeys(u["nazev"] for u in ulice if street_value(hotovo, u) is None))
    print(f"K LLM klasifikaci zbývá {len(zbyva)} názvů (dávky po {BATCH}).")
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if zbyva and not api_key:
        sys.exit("Chybí OPENROUTER_API_KEY. Klasifikace z Wikidat je uložená.")

    for i in range(0, len(zbyva), BATCH):
        davka = zbyva[i : i + BATCH]
        polozky = [{"id": item_id, "nazev": nazev} for item_id, nazev in enumerate(davka, 1)]
        prompt = PROMPT.format(
            kategorie="\n".join(f"- {k}" for k in KATEGORIE),
            ulice=json.dumps(polozky, ensure_ascii=False),
        )
        try:
            odpovedi = llm_answers(prompt, api_key, len(davka))
        except (requests.RequestException, ValueError) as error:
            sys.exit(f"Dávka {i // BATCH + 1} selhala: {error}. Skript lze spustit znovu.")

        for item_id, odpoved in odpovedi.items():
            kat = odpoved.get("kategorie")
            vysvetleni = odpoved.get("vysvetleni")
            if kat in KATEGORIE and isinstance(vysvetleni, str):
                hotovo[davka[item_id - 1]] = {
                    "kategorie": kat,
                    "vysvetleni": vysvetleni.strip(),
                    "zdroj": "llm",
                }

        write_json(OUT_FILE, hotovo)
        zpracovano = sum(nazev in hotovo for nazev in davka)
        print(f"  dávka {i // BATCH + 1}: uloženo {zpracovano}/{len(davka)}")
        if i + BATCH < len(zbyva):
            time.sleep(1)

    chybi = sum(nazev not in hotovo for nazev in zbyva)
    if chybi:
        sys.exit(f"Chybí klasifikace pro {chybi} názvů. Skript lze spustit znovu.")
    print(f"Hotovo → {OUT_FILE}")


if __name__ == "__main__":
    main()
