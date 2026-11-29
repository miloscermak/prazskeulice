# Pražské ulice v číslech

Volnočasový web o názvech pražských ulic a prostranství. Ukazuje jejich
původ, propojuje vybrané cedule s českou Wikipedií a má kvíz.

## Spuštění

Otevři `web/index.html` v prohlížeči. Připravená data jsou součástí
repozitáře a fungují i z disku. Netlify publikuje složku `web/` přímo.

```bash
python3 pipeline/03_sestav_data.py
```

Tím přegeneruješ `web/data.js` z uložených souborů. Stačí Python 3.10
nebo novější.

## Zdroje a metodika

- **Wikidata** dodávají výchozí seznam, vazbu „pojmenováno po“ (P138),
  údaje o osobách a odkazy do české Wikipedie.
- **Pražský uličník** slouží k ověření původu. Vyhledávač označuje odhady
  jazykového modelu a zobrazuje odkazy u doložených názvů.
  [Pražský uličník](https://prazskyulicnik.cz/)
- **RÚIAN** slouží k porovnání oficiálních názvů podle kódů. Soubor obsahuje
  kódy a názvy z výpisu ČÚZK k 30. září 2026. Ostatní části archivu se
  neukládají. [Výpis ČÚZK](https://services.cuzk.gov.cz/vfr/202609/)
  · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Poměr mužů a žen počítáme z názvů se shodou v RÚIAN, kde Wikidata
nebo ruční revize doložily jednu konkrétní osobu a údaj o jejím pohlaví.
Odhady, chybějící údaje a vyřazené záznamy uvádíme v metodice u grafu.

Ruční kontrola náhodného vzorku 100 modelových odpovědí je v
`pipeline/data/revize_vzorku.json`. Výsledky hodnotí shodu kategorie i
vysvětlení s citovaným heslem. Výběr vychází z dat před revizí a je v něm
uvedený výchozí commit a seed.

## Kontrola a aktualizace dat

```bash
python3 pipeline/05_porovnej_ruian.py --vystup rozdily.json
```

Výpis uvádí rozdíly v názvech, chybějící a sporné kódy a případné duplicity.
Nový měsíční archiv VFR lze načíst parametry `--archiv cesta.zip` a
`--zdroj https://…`. Použij soubor `OB_554782_UKSH` pro Prahu.

Pro obnovení Wikidat vytvoř virtuální prostředí a nainstaluj `requests`.
Krok 02 používá OpenRouter jen pro nezařazené názvy. Pokud takové zůstanou,
nastav předem `OPENROUTER_API_KEY`. Krok 04 je volitelný a jeho odhady
nevstupují do hlavního poměru mužů a žen.

```bash
python3 -m venv pipeline/.venv
source pipeline/.venv/bin/activate
python -m pip install -r pipeline/requirements.txt
python pipeline/01_stahni_wikidata.py
python pipeline/06_over_wikidata.py
python pipeline/02_klasifikuj_llm.py
python pipeline/03_sestav_data.py
```
