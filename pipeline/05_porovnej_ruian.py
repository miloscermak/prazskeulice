#!/usr/bin/env python3
"""Načte z archivu VFR názvy pražských ulic a vypíše rozdíly vůči Wikidatům."""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from common import DATA_DIR, read_json, write_json
from podklady import porovnej_ruian

VFR = "{urn:cz:isvs:ruian:schemas:VymennyFormatTypy:v1}"
ULICE = "{urn:cz:isvs:ruian:schemas:UliceIntTypy:v1}"


def load_archive(path, source):
    with ZipFile(path) as archive:
        (member,) = archive.namelist()
        match = re.fullmatch(r"([0-9]{8})_OB_554782_UKSH\.xml", member)
        if not match:
            raise ValueError("Archiv musí obsahovat měsíční výpis VFR pro Prahu (554782).")

        streets = {}
        collection = None
        with archive.open(member) as xml:
            for event, elem in ElementTree.iterparse(xml, events=("start", "end")):
                if elem.tag != VFR + "Ulice":
                    if event == "end" and collection is None:
                        elem.clear()
                    continue
                if event == "start" and collection is None:
                    collection = elem
                if event == "end":
                    if elem is collection:
                        break
                    code = elem.findtext(ULICE + "Kod")
                    name = elem.findtext(ULICE + "Nazev")
                    if not code or not name or code in streets:
                        raise ValueError(f"Chybějící nebo duplicitní kód pražské ulice: {code}")
                    streets[code] = name
                    elem.clear()
    if not streets:
        raise ValueError("Archiv neobsahuje žádné pražské ulice.")
    return {
        "datum": datetime.strptime(match[1], "%Y%m%d").date().isoformat(),
        "odkaz": source,
        "ulice": dict(sorted(streets.items(), key=lambda row: int(row[0]))),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archiv", type=Path, help="ZIP se stavovým výpisem VFR pro Prahu")
    parser.add_argument("--zdroj", help="veřejná adresa archivu pro uvedení zdroje")
    parser.add_argument("--vystup", type=Path, help="cesta pro JSON s rozdíly")
    args = parser.parse_args()
    if args.archiv:
        if not args.zdroj or not args.zdroj.startswith("https://"):
            parser.error("K archivu přidej veřejnou adresu zdroje přes --zdroj.")
        write_json(DATA_DIR / "ruian.json", load_archive(args.archiv, args.zdroj))

    ruian = read_json(DATA_DIR / "ruian.json")
    wikidata = read_json(DATA_DIR / "wikidata_overeni.json")
    current_snapshot = read_json(DATA_DIR / "ulice_wikidata.json")
    summary, differences = porovnej_ruian(current_snapshot, ruian, wikidata["kody"])
    for key, value in summary.items():
        print(f"{key} = {value}")
    if args.vystup:
        write_json(args.vystup, {"prehled": summary, **differences})


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
