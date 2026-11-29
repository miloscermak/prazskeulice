#!/usr/bin/env python3
"""
03 – Sloučí Wikidata + LLM klasifikaci, spočítá statistiky
a vygeneruje web/data.js (JS soubor, aby web fungoval i z file://).
"""

import json
import re
from collections import Counter
from unicodedata import normalize

from common import DATA_DIR, read_json, street_value, write_text

WEB_FILE = DATA_DIR.parent.parent / "web" / "data.js"
PREDLOZKY = set(
    "bez do k ke ku kolem kol mezi mimo na nad nade naproti o od ode okolo po pod pode podle "
    "pro proti před přede přes při s se skrz u v ve vedle vůči z za ze".split()
)


def profese_skupina(profese: list[str]) -> str:
    """Zhrubí seznam profesí z Wikidat do jedné skupiny."""
    text = " ".join(profese).lower()
    pravidla = [
        ("spisovatel|básník|dramatik|prozaik|novinář|publicist", "spisovatelé a novináři"),
        ("skladatel|hudebn|zpěva|dirigent|klavírist|houslist", "hudebníci"),
        ("malíř|sochař|architekt|grafik|fotograf|výtvarn", "výtvarníci a architekti"),
        ("herec|herečka|režisér|divad", "herci a filmaři"),
        ("věde?[ck]|fyzi[kč]|chemi[kč]|matemati[kč]|biolo|lékař|astronom|histori[kč]|filozof|filolog|přírodověd", "vědci a lékaři"),
        ("politi[kč]|prezident|diplomat|státní[kc]", "politici"),
        ("voják|generál|důstojník|legionář|odbojář|letec|plukovník", "vojáci a odbojáři"),
        ("kněz|teolog|biskup|kazatel|duchovní", "duchovní"),
        ("sportovec|atlet|fotbalista|gymnasta", "sportovci"),
        ("pedagog|učitel", "pedagogové"),
    ]
    for vzor, skupina in pravidla:
        if re.search(vzor, text):
            return skupina
    return "ostatní"


def main() -> None:
    ulice = read_json(DATA_DIR / "ulice_wikidata.json")
    if not ulice:
        raise SystemExit("Seznam ulic je prázdný. Stávající webová data zůstávají uložená.")
    klasifikace = read_json(DATA_DIR / "klasifikace.json")
    pohlavi_dopl = {}
    if (DATA_DIR / "pohlavi_doplnene.json").exists():
        pohlavi_dopl = read_json(DATA_DIR / "pohlavi_doplnene.json")
        print(f"Načteno doplněné pohlaví pro {len(pohlavi_dopl)} ulic (skript 04).")

    kategorie = Counter()
    pohlavi = Counter()
    profese = Counter()
    zaznamy = []

    for u in ulice:
        nazev = normalize("NFC", u["nazev"].strip())
        if not nazev:
            raise SystemExit(f"Záznam {u['qid']} nemá název. Webová data se nepřepsala.")
        k = street_value(klasifikace, u, {"kategorie": "nezarazeno", "vysvetleni": ""})
        kategorie[k["kategorie"]] += 1
        zaznamy.append(
            {"n": nazev, "k": k["kategorie"], "v": k.get("vysvetleni", "")}
        )
        if k["kategorie"] == "osoba":
            p = u.get("pohlavi") or street_value(pohlavi_dopl, u)
            if p in ("muž", "žena"):
                pohlavi[p] += 1
            else:
                pohlavi["neznámé"] += 1
            if u.get("profese"):
                profese[profese_skupina(u["profese"])] += 1
    # Jazykové statistiky používají stejné názvy jako vyhledávání.
    nazvy = [zaznam["n"] for zaznam in zaznamy]
    delky = sorted(nazvy, key=len)
    pripony = Counter()
    for n in nazvy:
        slovo = n.split()[-1].lower()
        for prip in ("ova", "ská", "cká", "ní", "ná", "ého", "ých"):
            if slovo.endswith(prip):
                pripony["-" + prip] += 1
                break
    prvni_pismena = Counter(
        "Ch" if n.lower().startswith("ch") else n[0].upper()
        for n in nazvy
        if n[0].isalpha()
    )
    predlozkove = 0
    for n in nazvy:
        slova = n.lower().split(maxsplit=1)
        if len(slova) == 2 and slova[0] in PREDLOZKY:
            predlozkove += 1


    data = {
        "celkem": len(ulice),
        "kategorie": dict(kategorie.most_common()),
        "pohlavi": dict(pohlavi),
        "profese": dict(profese.most_common()),
        "jazyk": {
            "nejdelsi": delky[-5:][::-1],
            "nejkratsi": delky[:5],
            "pripony": dict(pripony.most_common()),
            "predlozkove": predlozkove,
            "pismena": dict(prvni_pismena.most_common()),
        },
        "ulice": zaznamy,
    }

    # Jeden záznam na řádek usnadňuje kontrolu změn v Gitu.
    radky = ["window.ULICE_DATA = {"]
    for klic, hodnota in data.items():
        if klic != "ulice":
            radky.append(f'  "{klic}": {json.dumps(hodnota, ensure_ascii=False)},')
    radky.append('  "ulice": [')
    radky.append(",\n".join(
        "    " + json.dumps(zaznam, ensure_ascii=False, separators=(",", ":"))
        for zaznam in zaznamy
    ))
    radky.extend(["  ]", "};", ""])
    write_text(WEB_FILE, "\n".join(radky))
    if kategorie["nezarazeno"]:
        print(f"Bez klasifikace: {kategorie['nezarazeno']} záznamů.")

    print(f"Hotovo → {WEB_FILE}")
    print(f"Celkem {len(ulice)} ulic. Kategorie:")
    for k, v in kategorie.most_common():
        print(f"  {k:18s} {v:5d}  ({v / len(ulice) * 100:.1f} %)")
    if pohlavi:
        print(f"\nGender gap: {pohlavi.get('muž', 0)} mužů vs. {pohlavi.get('žena', 0)} žen")
    print("\nOtevři web/index.html v prohlížeči.")


if __name__ == "__main__":
    main()
