#!/usr/bin/env python3
"""Aktualizuje kódy RÚIAN, jednotlivé osoby a odkazy do české Wikipedie."""

from collections import defaultdict
from datetime import date

from common import DATA_DIR, read_json, write_json
from wikidata import qid, sparql, val

KODY = """
SELECT DISTINCT ?ulice ?kod WHERE {
  VALUES ?typ { wd:Q79007 wd:Q174782 }
  ?ulice wdt:P31 ?typ; wdt:P131* wd:Q1085; wdt:P4533 ?kod.
}
"""

OSOBY = """
SELECT DISTINCT ?ulice ?po ?clovek ?pohlavi ?wiki WHERE {{
  VALUES ?ulice {{ {qids} }}
  ?ulice wdt:P138 ?po.
  OPTIONAL {{ ?po wdt:P31 wd:Q5 . BIND(true AS ?clovek) }}
  OPTIONAL {{ ?po wdt:P21 ?pohlavi }}
  OPTIONAL {{ ?wiki schema:about ?po; schema:isPartOf <https://cs.wikipedia.org/> }}
}}
"""

POHLAVI = {"Q6581097": "muž", "Q6581072": "žena"}


def podklady(kody, wikidata, snapshot):
    original = {u["qid"] for u in snapshot}
    codes = defaultdict(set)
    for row in kody:
        street, code = qid(val(row, "ulice")), val(row, "kod")
        if street in original and code:
            codes[street].add(code)

    eponyms = defaultdict(set)
    humans = {}
    for row in wikidata:
        street, person = qid(val(row, "ulice")), qid(val(row, "po"))
        eponyms[street].add(person)
        if val(row, "clovek") != "true":
            continue
        entry = humans.setdefault((street, person), {"pohlavi": set(), "wiki": None})
        sex = qid(val(row, "pohlavi"))
        if sex:
            entry["pohlavi"].add(sex)
        if val(row, "wiki"):
            entry["wiki"] = val(row, "wiki")

    individuals = {}
    for (street, person), record in humans.items():
        if len(eponyms[street]) != 1:
            continue
        values = record["pohlavi"]
        gender = POHLAVI.get(next(iter(values))) if len(values) == 1 else None
        individuals[street] = {"po": person, "pohlavi": gender, "wiki": record["wiki"]}

    return {
        "datum": date.today().isoformat(),
        "kody": {street: sorted(values) for street, values in sorted(codes.items())},
        "osoby": dict(sorted(individuals.items())),
    }


def main():
    snapshot = read_json(DATA_DIR / "ulice_wikidata.json")
    codes = sparql(KODY)["results"]["bindings"]
    if not codes:
        raise SystemExit("Wikidata vrátila prázdný seznam kódů.")
    candidates = [street["qid"] for street in snapshot if street["po_je_clovek"]]
    people = []
    for start in range(0, len(candidates), 85):
        qids = " ".join("wd:" + candidate for candidate in candidates[start:start + 85])
        people.extend(sparql(OSOBY.format(qids=qids))["results"]["bindings"])
        print(f"Zkontrolováno {min(start + 85, len(candidates))}/{len(candidates)} záznamů.")
    if candidates and not people:
        raise SystemExit("Wikidata vrátila prázdný seznam osob.")
    write_json(DATA_DIR / "wikidata_overeni.json", podklady(codes, people, snapshot))


if __name__ == "__main__":
    main()
