#!/usr/bin/env python3
"""
01 – Stáhne pražské ulice a náměstí z Wikidat přes SPARQL.

Ke každé ulici zjistí, zda má vlastnost P138 (pojmenováno po),
a pokud je eponym člověk, přidá pohlaví, profese, národnost a roky života.

Výstup: data/ulice_wikidata.json
"""

import re
import time

import requests

from common import DATA_DIR, write_json

ENDPOINT = "https://query.wikidata.org/sparql"
HEADERS = {
    "User-Agent": "PrazskeUliceStats/1.0 (osobni datovy projekt)",
    "Accept": "application/sparql-results+json",
}

OUT_FILE = DATA_DIR / "ulice_wikidata.json"

# Q79007 = ulice, Q174782 = náměstí
QUERY = """
SELECT DISTINCT ?ulice ?uliceLabel ?uredniNazev ?po ?poLabel ?poTyp ?pohlavi ?profeseLabel
       ?narozeni ?umrti ?obcanstviLabel
WHERE {
  VALUES ?typ { wd:Q79007 wd:Q174782 }
  # Dva duplicitní body v Řepích. Ulice s kódy RÚIAN jsou Q125531445 a Q125531447.
  FILTER(?ulice NOT IN (wd:Q121539456, wd:Q121539462))
  ?ulice wdt:P31 ?typ ;
         wdt:P131* wd:Q1085 .
  OPTIONAL { ?ulice wdt:P1448 ?uredniNazev . FILTER(LANG(?uredniNazev) = "cs") }
  OPTIONAL {
    ?ulice wdt:P138 ?po .
    OPTIONAL { ?po wdt:P31 wd:Q5 . BIND(wd:Q5 AS ?poTyp) }
    OPTIONAL { ?po wdt:P21 ?pohlavi . }
    OPTIONAL { ?po wdt:P106 ?profese . }
    OPTIONAL { ?po wdt:P569 ?narozeni . }
    OPTIONAL { ?po wdt:P570 ?umrti . }
    OPTIONAL { ?po wdt:P27 ?obcanstvi . }
  }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "cs,en". }
}
"""


def sparql(query: str, retries: int = 3) -> dict:
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(
                ENDPOINT, params={"query": query}, headers=HEADERS, timeout=120
            )
            response.raise_for_status()
            return response.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as error:
            if isinstance(error, requests.HTTPError):
                status = error.response.status_code
                if status != 429 and status < 500:
                    raise
            if attempt == retries:
                raise
            wait = 10 * attempt
            print(f"  Wikidata neodpověděla úspěšně. Další pokus za {wait} s…")
            time.sleep(wait)


def val(binding: dict, key: str) -> str | None:
    return binding.get(key, {}).get("value")


def qid(uri: str | None) -> str | None:
    return uri.rsplit("/", 1)[-1] if uri else None


def year(date: str | None) -> str | None:
    match = re.match(r"([+-]?[0-9]{4,})-", date or "")
    return str(int(match[1])) if match else None


def single_value(values) -> str | None:
    return next(iter(values)) if len(values) == 1 else None


def street_records(rows: list[dict]) -> list[dict]:
    ulice = {}
    for binding in rows:
        u_qid = qid(val(binding, "ulice"))
        if not u_qid:
            raise ValueError("Chybí identifikátor ulice.")
        popisek = (val(binding, "uliceLabel") or "").strip()
        u = ulice.setdefault(u_qid, {"popisek": popisek, "uredni_nazvy": set(), "eponymy": {}})
        uredni_nazev = (val(binding, "uredniNazev") or "").strip()
        if uredni_nazev:
            u["uredni_nazvy"].add(uredni_nazev)
        po_qid = qid(val(binding, "po"))
        if not po_qid:
            continue
        po = u["eponymy"].setdefault(
            po_qid, {"nazev": val(binding, "poLabel"), "clovek": False,
                     "pohlavi": set(), "profese": set(), "narozeni": set(),
                     "umrti": set(), "obcanstvi": set()},
        )
        po["clovek"] |= qid(val(binding, "poTyp")) == "Q5"
        pohlavi = {"Q6581097": "muž", "Q6581072": "žena"}.get(qid(val(binding, "pohlavi")))
        for klic, hodnota in (
            ("pohlavi", pohlavi),
            ("profese", val(binding, "profeseLabel")),
            ("narozeni", year(val(binding, "narozeni"))),
            ("umrti", year(val(binding, "umrti"))),
            ("obcanstvi", val(binding, "obcanstviLabel")),
        ):
            if hodnota:
                po[klic].add(hodnota)

    zaznamy = []
    for u_qid, u in ulice.items():
        # Český úřední název má přednost před popiskem typu „Papírenská (Praha)“.
        nazev = single_value(u["uredni_nazvy"]) or u["popisek"]
        if not nazev or nazev == u_qid:
            raise ValueError(f"Chybí název ulice ({u_qid}).")
        eponymy = u["eponymy"]
        po_qid = single_value(eponymy.keys())
        po = eponymy.get(po_qid, {})
        zaznam = {
            "qid": u_qid,
            "nazev": nazev,
            "po_qid": po_qid,
            "po_nazev": po.get("nazev"),
            "po_je_clovek": po.get("clovek", False),
            "pohlavi": single_value(po.get("pohlavi", set())),
            "profese": sorted(po.get("profese", [])),
            "narozeni": single_value(po.get("narozeni", set())),
            "umrti": single_value(po.get("umrti", set())),
            "obcanstvi": single_value(po.get("obcanstvi", set())),
        }
        if len(eponymy) > 1:
            zaznam["po_qids"] = sorted(eponymy)
        zaznamy.append(zaznam)
    return zaznamy


def main() -> None:
    print("Stahuji pražské ulice z Wikidat (může trvat i minutu)…")
    rows = sparql(QUERY)["results"]["bindings"]
    print(f"  {len(rows)} řádků (jedna ulice může mít víc řádků kvůli profesím).")
    if not rows:
        raise SystemExit("Wikidata vrátila prázdný výsledek. Stávající data zůstávají uložená.")
    ulice = street_records(rows)
    OUT_FILE.parent.mkdir(exist_ok=True)
    write_json(OUT_FILE, ulice)

    s_p138 = sum(1 for u in ulice if u["po_qid"] or u.get("po_qids"))
    s_lide = sum(1 for u in ulice if u["po_je_clovek"])
    print(f"\nHotovo: {len(ulice)} záznamů → {OUT_FILE}")
    print(f"  s vyplněným P138 (pojmenováno po): {s_p138}")
    print(f"  z toho po jedné osobě: {s_lide}")
    print("\nDalší krok: python 02_klasifikuj_llm.py")


if __name__ == "__main__":
    main()
