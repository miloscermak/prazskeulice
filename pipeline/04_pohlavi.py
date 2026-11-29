#!/usr/bin/env python3
"""
04 – Doplní pohlaví eponyma u ulic kategorie "osoba", kde ho Wikidata nezná.

Dvě fáze:
1. Heuristika na tvaru názvu (odhad podle české gramatiky):
   - genitiv ženských jmen a příjmení (Milady Horákové, Němcové, Krásnohorské)
   - přivlastňovací a genitivní tvary mužských jmen (-ova, -ého, Jana Masaryka…)
2. Zbytek po dávkách přes LLM (OpenRouter), s využitím vysvětlení z klasifikace.

Výstup: data/pohlavi_doplnene.json  {nazev_ulice: "muž" | "žena" | "nejasné"}
Poté znovu spusť 03_sestav_data.py.
"""

import json
import os
import re
import sys
import time
import requests

from common import DATA_DIR, llm_answers, read_json, street_value, write_json

BATCH = 40
OUT_FILE = DATA_DIR / "pohlavi_doplnene.json"

# genitivy častých ženských křestních jmen (první slovo dvouslovného názvu)
ZENSKA_JMENA = re.compile(
    r"^(milady|boženy|elišky|anežky|marie|anny|ludmily|olgy|hany|věry|zdeňky|"
    r"jarmily|libuše|růženy|terezy|kateřiny|barbory|johanky|zuzany|emy|"
    r"karoliny|karolíny|julie|heleny|magdaleny|magdalény|františky|josefiny|"
    r"vlasty|dany|evy|ireny|marty|alžběty|žofie|drahomíry|doubravky|gabriely|"
    r"otýlie|antonie|hermíny|amálie|berty|kláry|lidmily|charlotty|adély)\b",
    re.IGNORECASE,
)
# genitivy častých mužských křestních jmen
MUZSKA_JMENA = re.compile(
    r"^(jana|karla|petra|pavla|josefa|jiřího|františka|václava|antonína|"
    r"jaroslava|miroslava|vladimíra|ladislava|stanislava|bohumila|emila|"
    r"eduarda|rudolfa|otakara|přemysla|vratislava|zdeňka|tomáše|matěje|"
    r"jakuba|martina|ondřeje|michala|milana|romana|viktora|huga|maxe|"
    r"bedřicha|vojtěcha|jindřicha|richarda|roberta|alberta|artura|leoše|"
    r"aloise|ferdinanda|gustava|huberta|ignáce|kamila|norberta|oldřicha|"
    r"prokopa|radima|svatopluka|šimona|teodora|valentina|viléma|zikmunda)\b",
    re.IGNORECASE,
)

PROMPT = """U každé pražské ulice pojmenované po člověku urči pohlaví této osoby.
Dostaneš id, název ulice a odhad původu jejího názvu.
Pokud jde o skupinu lidí nebo původ nelze spolehlivě určit, použij "nejasné".
Vrať právě jednu odpověď pro každé id, hodnotu id zachovej.
Odpověz pouze JSON polem: [{{"id": 1, "pohlavi": "muž" | "žena" | "nejasné"}}]

Ulice:
{ulice}"""


def heuristika(nazev: str) -> str | None:
    n = nazev.strip()
    slova = n.split()
    if not slova:
        return None
    if any(slovo.lower() in ("bratří", "sester", "manželů", "rodiny", "rodu") for slovo in slova):
        return None
    if slova[0].lower() in ("jana", "petra", "pavla", "martina", "kamila", "romana"):
        return None
    posledni = slova[-1].lower()
    # ženské tvary: Horákové, Němcové; Krásnohorské (adjektivní příjmení)
    if posledni.endswith("ové"):
        return "žena"
    if ZENSKA_JMENA.match(n):
        return "žena"
    if MUZSKA_JMENA.match(n):
        return "muž"
    # mužské tvary: Jungmannova, Wolkerova, Pošepného, Mácův…
    if posledni.endswith(("ova", "ovo", "ův")) and len(slova) == 1:
        return "muž"
    if posledni.endswith("ého"):
        return "muž"
    return None


def main() -> None:
    ulice = read_json(DATA_DIR / "ulice_wikidata.json")
    klasifikace = read_json(DATA_DIR / "klasifikace.json")
    hotovo = read_json(OUT_FILE) if OUT_FILE.exists() else {}
    jmena = {}
    for u in ulice:
        puvod = street_value(klasifikace, u, {})
        if (puvod.get("kategorie") != "osoba" or u.get("pohlavi")
                or puvod.get("pohlavi") or street_value(hotovo, u)):
            continue
        klic = u["qid"] if u["qid"] in klasifikace else u["nazev"]
        jmena[klic] = (u["nazev"], puvod.get("vysvetleni", ""))

    zbyva = []
    for klic, (nazev, _) in jmena.items():
        pohlavi = heuristika(nazev)
        if pohlavi:
            hotovo[klic] = pohlavi
        else:
            zbyva.append(klic)
    if len(jmena) > len(zbyva) or not OUT_FILE.exists():
        write_json(OUT_FILE, hotovo)
    print(f"Heuristika vyřešila {len(jmena) - len(zbyva)} názvů. K LLM zbývá {len(zbyva)}.")

    api_key = os.environ.get("OPENROUTER_API_KEY")
    if zbyva and not api_key:
        sys.exit("Chybí OPENROUTER_API_KEY. Heuristická část je uložená.")

    for i in range(0, len(zbyva), BATCH):
        davka = zbyva[i : i + BATCH]
        polozky = [
            {"id": item_id, "nazev": jmena[klic][0], "puvod": jmena[klic][1]}
            for item_id, klic in enumerate(davka, 1)
        ]
        prompt = PROMPT.format(ulice=json.dumps(polozky, ensure_ascii=False))
        try:
            odpovedi = llm_answers(prompt, api_key, len(davka))
        except (requests.RequestException, ValueError) as error:
            sys.exit(f"Dávka {i // BATCH + 1} selhala: {error}. Skript lze spustit znovu.")

        for item_id, odpoved in odpovedi.items():
            pohlavi = odpoved.get("pohlavi")
            if pohlavi in ("muž", "žena", "nejasné"):
                hotovo[davka[item_id - 1]] = pohlavi

        write_json(OUT_FILE, hotovo)
        zpracovano = sum(nazev in hotovo for nazev in davka)
        print(f"  dávka {i // BATCH + 1}: uloženo {zpracovano}/{len(davka)}")
        if i + BATCH < len(zbyva):
            time.sleep(1)

    chybi = sum(nazev not in hotovo for nazev in zbyva)
    if chybi:
        sys.exit(f"Chybí odpověď pro {chybi} názvů. Skript lze spustit znovu.")
    print(f"Hotovo → {OUT_FILE}. Spusť 03_sestav_data.py.")


if __name__ == "__main__":
    main()
