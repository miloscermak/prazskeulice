# Pražské ulice v číslech

Statistiky o názvech pražských ulic a náměstí, vyhledávání jejich původu
a kvíz. Web pracuje se staženým souborem 8 064 záznamů z Wikidat.

## Spuštění webu

Otevři `web/index.html` v prohlížeči. Data už jsou v repozitáři.
Web běží i z disku. Netlify publikuje složku `web/` přímo.

## Přegenerování webových dat

Ze složky projektu spusť `python3 pipeline/03_sestav_data.py`.
Skript vytvoří `web/data.js` z uložených JSON souborů.
K tomuto kroku stačí Python 3.10 nebo novější.

## Aktualizace zdrojových dat

Spusť z kořene projektu. Kroky 02 a 04 používají OpenRouter, pokud ještě
zbývají názvy k doplnění. Před jejich spuštěním v takovém případě nastav
`OPENROUTER_API_KEY` v prostředí.

```bash
python3 -m venv pipeline/.venv
source pipeline/.venv/bin/activate
python -m pip install -r pipeline/requirements.txt

python pipeline/01_stahni_wikidata.py
python pipeline/02_klasifikuj_llm.py
python pipeline/04_pohlavi.py
python pipeline/03_sestav_data.py
```

- **01** stáhne z Wikidat názvy ulic a náměstí a údaje o tom, po kom nebo
  po čem se jmenují (P138). U více možností uchová jejich identifikátory.
- **02** přiřadí kategorii. Při opakovaném spuštění použije uložené odpovědi
  a ruční opravy. Další dávka jde do modelu jen pro dosud nezařazené názvy.
- **04** doplní pohlaví tam, kde v kategorii „osobnosti“ chybí. Nejprve
  zkusí jazyková pravidla, u zbytku použije model. Ukládá i výsledek „nejasné“.
- **03** sestaví statistiky a vyhledávací data. Chybějící klasifikace mají
  vlastní položku „nezařazeno“. Podíly mužů a žen se počítají z ulic, kde
  je v datech jedno z těchto dvou pohlaví.

## Jak číst výsledky

Stažené položky zachycují stav Wikidat v době sběru. Mohou obsahovat
duplicitní a historické názvy i další prostranství. Původ názvu je u řady
ulic odhadem modelu. Ručně opravené záznamy mají v `klasifikace.json`
pole `zdroj: revize` a odkaz. Stejnojmenné ulice může ruční revize rozlišit
podle identifikátoru Wikidat. Pro dohledání jednotlivých názvů a jejich
historie slouží [Pražský uličník](https://prazskyulicnik.cz/).
