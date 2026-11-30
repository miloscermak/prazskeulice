const KAT_NAZVY = {
  osoba: "osobnosti", skupina: "rodiny a skupiny", postava: "bájné a literární postavy", svaty_cirkev: "světci a církev", obec_cz: "česká města a obce",
  geografie_cz: "česká geografie", zahranici: "zahraničí", rostlina: "rostliny",
  houba: "houby", zvire: "zvířata", remeslo_profese: "řemesla a profese",
  udalost_datum: "události a data", mistni_nazev: "pomístní názvy",
  vlastnost: "vzhled a charakter", ostatni: "ostatní", nezarazeno: "nezařazeno",
};

const FEJKY = [
  "Na Přeslici","Pod Vejminkem","U Tří kominíků","Na Kropence","K Sušírně",
  "Mezi Ovčíny","Za Flusárnou","Na Cvrčkově","U Slepé lávky","Pod Kozím hrádkem",
  "Šindelářská","Mydlářova","Cínařská","Voskařská","Přadlácká",
  "Loupežnická","Mlhová","Ohnivá","Kapradinová","Ostružinová",
  "Datlí","Rorýsí","Ježčí","Kuní","Vydří",
  "Bochníkova","Klobouková","Vřetenová","Šalamounská","Petrklíčová",
  "Na Zvonařce Horní","U Staré šatlavy","Pod Trdlicí","Na Houpačkách","K Zvonici",
  "Řemenářská","Kolomazná","Perleťová","Sanytrová","Kvasničná",
  "Bratří Vránových","Anežky Hodinové","Vavřincova","Dorotina","Zikmundovská",
  "Na Ztracence","U Vodníkovy tůně","Pod Sedmikráskou","Za Větrolamem","Na Kohoutku",
  "Slaměná","Oblačná","Půlnoční","Zrcadlová","Malinová stezka"
];

const id = name => document.getElementById(name);
const fmt = new Intl.NumberFormat("cs-CZ").format;
const decimal = new Intl.NumberFormat("cs-CZ", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format;
const percent = (count, total) => decimal(count / total * 100) + " %";
const categoryName = key => Object.hasOwn(KAT_NAZVY, key) ? KAT_NAZVY[key] : key;
const searchKey = text => text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");

function element(tag, cssClass, text) {
  const el = document.createElement(tag);
  if (cssClass) el.className = cssClass;
  if (text !== undefined) el.textContent = text;
  return el;
}

function barChart(container, counts, total) {
  const entries = Object.entries(counts);
  const max = Math.max(...Object.values(counts));
  for (const [key, count] of entries) {
    const row = element("div", "bar-row");
    const track = element("div", "bar-track");
    const bar = element("div", "bar");
    bar.style.width = count / max * 100 + "%";
    track.append(bar);
    row.append(
      element("div", "bar-label", categoryName(key)),
      track,
      element("div", "bar-val", fmt(count) + " · " + percent(count, total)),
    );
    container.append(row);
  }
}

function renderGender(genders, method, categories, registry) {
  const men = genders["muž"] ?? 0;
  const women = genders["žena"] ?? 0;
  const known = men + women;
  id("g-muzi").textContent = fmt(men);
  id("g-zeny").textContent = fmt(women);
  const notes = [];
  if (known) {
    id("g-muzi-pct").textContent = percent(men, known);
    id("g-zeny-pct").textContent = percent(women, known);
    notes.push("Základem výpočtu je " + fmt(known) + " názvů s doloženou vazbou na konkrétní osobu a údajem o pohlaví.");
  }
  if (women) {
    notes.push("Na jednu ulici po ženě připadá " + decimal(men / women) + " ulic po mužích.");
  }
  id("g-note").textContent = notes.join(" ");
  const breakdown = [
    [method.wikidata, "názvů má doloženou vazbu a pohlaví ve strukturovaných datech Wikidat."],
    [method.rucne, "názvů jsme doložili ručně."],
    [method.odhady, "dalších záznamů má odhad nebo údaj ze staršího exportu bez nové opory."],
    [method.bez_udaje, "dalších záznamů nemá údaj o pohlaví."],
    [method.mimo_vyber, "záznamů jsme vynechali kvůli neshodě kódu nebo názvu v registru."],
    [categories.skupina, "doložených názvů po rodinách či skupinách má vlastní kategorii."],
    [categories.postava, "doložených názvů po bájných nebo literárních postavách má vlastní kategorii."],
  ];
  const list = id("g-method");
  if (registry) {
    list.append(element("li", "", "Soubor jsme omezili na záznamy se shodným kódem a názvem v RÚIAN."));
  }
  for (const [count, label] of breakdown) {
    if (count) list.append(element("li", "", fmt(count) + " " + label));
  }

}

function fact(title, content) {
  const card = element("div", "fact");
  card.append(element("h3", "", title), content);
  id("facts").append(card);
}

function factList(title, rows) {
  if (!rows.length) return;
  const list = element("ul");
  for (const [label, value] of rows) {
    const row = element("li");
    row.append(element("span", "", label), element("span", "", fmt(value)));
    list.append(row);
  }
  fact(title, list);
}

function renderFacts(language) {
  factList("Nejdelší názvy", language.nejdelsi.map(name => [name, [...name].length]));
  factList("Nejkratší názvy", language.nejkratsi.map(name => [name, [...name].length]));
  factList("Vybrané koncovky", Object.entries(language.pripony).slice(0, 6));
  fact("Předložkové názvy", element(
    "p", "big", fmt(language.predlozkove) + " ulic začíná předložkou (Na, Pod, U, Ke, Ve…)",
  ));

  const letters = Object.entries(language.pismena)
    .filter(([letter]) => /^\p{L}+$/u.test(letter))
    .sort((a, b) => b[1] - a[1]);
  if (letters.length) {
    const minimum = letters.at(-1)[1];
    const rare = letters.filter(([, count]) => count === minimum).map(([letter]) => letter);
    factList("Písmena na startu", [
      ...letters.slice(0, 4).map(([letter, count]) => ["nejčastěji " + letter, count]),
      ["nejvzácněji " + rare.join(", "), minimum],
    ]);
  }
}

function externalLink(label, url) {
  if (typeof url !== "string" || !url.startsWith("https://")) return null;
  const link = element("a", "", label);
  link.href = url;
  return link;
}

function sourceName(street) {
  if (street.z === "llm") return "Odhad modelu";
  if (street.z === "wikidata") return "Z Wikidat";
  if (street.z === "revize") return "Doloženo zdrojem";
  return "";
}

function streetCard(street) {
  const card = element("article", "hit");
  const header = element("div", "hit-head");
  header.append(element("h3", "sign", street.n), element("span", "kat", categoryName(street.k)));
  card.append(header);
  if (street.v) card.append(element("p", "meta", street.v));
  if (street.r) card.append(element("p", "meta", "Název v RÚIAN je " + street.r + "."));
  if (street.m) card.append(element("p", "meta", "Bez shody kódu v porovnávaném výpisu RÚIAN."));
  const info = element("div", "hit-sources");
  const label = sourceName(street);
  if (label) info.append(element("span", "source-label", label));
  const source = externalLink("Zdroj původu", street.o || (street.q && "https://www.wikidata.org/wiki/" + street.q));
  const wiki = externalLink("Česká Wikipedie", street.w);
  if (source) info.append(source);
  if (wiki) info.append(wiki);
  if (info.childElementCount) card.append(info);
  // Sdílecí kartička (card.js). Bez ní výsledek funguje dál.
  if (typeof shareControls === "function") card.append(shareControls(street, window.ULICE_DATA));
  return card;
}

function renderEvidence(data) {
  const root = id("data-sources");
  const registry = data.srovnani_ruian;
  const review = data.revize_vzorku;
  if (registry) {
    const block = element("article", "fact");
    const date = new Intl.DateTimeFormat("cs-CZ", { timeZone: "UTC", dateStyle: "medium" })
      .format(new Date(registry.datum));
    block.append(
      element("h3", "", "Srovnání s RÚIAN"),
      element("p", "", fmt(registry.shody_kodu) + " názvů má shodný kód. "
        + fmt(registry.jen_v_ruian) + " kódů je jen v RÚIAN, "
        + fmt(registry.bez_shody + registry.sporne_kody) + " záznamů Wikidat je bez jednoznačné shody. "
        + fmt(registry.rozdilny_nazev) + " názvů se liší i při shodném kódu."),
    );
    const link = externalLink("Výpis ČÚZK k " + date, registry.odkaz);
    if (link) block.append(link);
    root.append(block);
  }
  if (review) {
    const block = element("article", "fact");
    block.append(
      element("h3", "", "Sto odpovědí pod lupou"),
      element("p", "", fmt(review.shoda ?? 0) + " se věcně shodovalo se zdrojem, "
        + fmt(review.neshoda ?? 0) + " mělo chybu v kategorii nebo vysvětlení a "
        + fmt(review.hranice ?? 0) + " bylo na hranici kategorií."),
    );
    root.append(block);
  }
  if (data.wikipedie) {
    const block = element("article", "fact");
    block.append(
      element("h3", "", "Od cedule k Wikipedii"),
      element("p", "", "U " + fmt(data.wikipedie) + " názvů se z vyhledávače proklikneš na českou Wikipedii."),
    );
    root.append(block);
  }
  id("sec-zdroje").hidden = root.childElementCount === 0;
}

function initSearch(streets) {
  const input = id("q");
  const out = id("vysledky");
  const status = id("search-status");
  const limit = 8;
  let names;

  input.addEventListener("input", () => {
    out.replaceChildren();
    const term = searchKey(input.value.trim());
    if (term.length < 2) {
      status.textContent = term ? "Zadej alespoň dva znaky." : "";
      return;
    }

    names ??= streets.map(street => [searchKey(street.n), searchKey(street.r || "")]);
    const exact = [], starts = [], other = [];
    let count = 0;
    for (const [index, [name, official]] of names.entries()) {
      const matched = [name, official].filter(value => value.includes(term));
      if (!matched.length) continue;
      count++;
      const group = matched.includes(term) ? exact : matched.some(value => value.startsWith(term)) ? starts : other;
      if (group.length < limit) group.push(streets[index]);
    }
    const hits = [...exact, ...starts, ...other].slice(0, limit);
    status.textContent = count
      ? "Zobrazeno " + fmt(hits.length) + " z " + fmt(count) + " výsledků."
      : "V datech jsme takový název nenašli.";
    out.append(...hits.map(streetCard));
  });

  const linkedStreet = new URLSearchParams(window.location.search).get("ulice");
  if (linkedStreet) {
    input.value = linkedStreet;
    input.dispatchEvent(new Event("input"));
  }

  const browse = id("nahodna-cedule");
  const reviewed = streets.filter(street => street.z === "revize" && street.o && !street.m && !street.r);
  if (reviewed.length) {
    let last;
    browse.hidden = false;
    browse.addEventListener("click", () => {
      const candidates = reviewed.length > 1 ? reviewed.filter(street => street !== last) : reviewed;
      last = candidates[Math.floor(Math.random() * candidates.length)];
      input.value = "";
      status.textContent = "Náhodná doložená cedule: " + last.n + ".";
      out.replaceChildren(streetCard(last));
    });
  }
}

function initQuiz(streets, extraNames = [], registry = null) {
  const normalize = name => searchKey(name.trim()).replace(/\s+/g, " ");
  const realNames = new Set([...streets.map(street => street.n), ...extraNames].map(normalize));
  const fakeStreets = FEJKY.filter(name => !realNames.has(normalize(name))).map(name => ({ n: name }));
  const actualStreets = streets.filter(street => !street.m && !street.r);
  if (!fakeStreets.length || !actualStreets.length) return;
  if (registry) {
    id("kviz-uvod").textContent += " Skutečná jména bereme z názvů se shodou v RÚIAN.";
  }

  const sign = id("kviz-nazev");
  const feedback = id("kviz-feedback");
  const real = id("btn-real");
  const fake = id("btn-fake");
  const next = id("btn-dalsi");
  let street, isFake, answered, correct = 0, total = 0;

  function question(moveFocus = false) {
    isFake = Math.random() < 0.5;
    const pool = isFake ? fakeStreets : actualStreets;
    street = pool[Math.floor(Math.random() * pool.length)];
    answered = false;
    sign.textContent = street.n;
    feedback.replaceChildren();
    real.hidden = fake.hidden = false;
    next.hidden = true;
    if (moveFocus) real.focus();
  }

  function answer(guessedReal) {
    if (answered) return;
    answered = true;
    total++;
    const right = guessedReal !== isFake;
    if (right) correct++;
    const detail = isFake
      ? "Tuhle jsme si vymysleli."
      : "Existuje. Kategorie " + categoryName(street.k) + (street.v ? " · " + street.v : "");
    feedback.replaceChildren(
      element("span", right ? "spravne" : "spatne", right ? "Správně!" : "Vedle."),
      " " + detail,
    );
    if (!isFake && street.o) {
      const link = externalLink("Zdroj původu", street.o);
      if (link) feedback.append(" · ", link);
    }
    id("kviz-spravne").textContent = fmt(correct);
    id("kviz-celkem").textContent = fmt(total);
    real.hidden = fake.hidden = true;
    next.hidden = false;
    next.focus();
  }

  real.addEventListener("click", () => answer(true));
  fake.addEventListener("click", () => answer(false));
  next.addEventListener("click", () => question(true));
  id("sec-kviz").hidden = false;
  question();
}

function init(data) {
  if (!data?.ulice?.length) {
    id("data-status").textContent = "Data o ulicích se nepodařilo načíst.";
    id("data-status").hidden = false;
    return;
  }

  id("celkem").textContent = fmt(data.celkem) + " ";
  barChart(id("kategorie-chart"), data.kategorie, data.celkem);
  renderGender(data.pohlavi, data.pohlavi_metodika ?? {}, data.kategorie, data.srovnani_ruian);
  renderEvidence(data);
  const professionTotal = Object.values(data.profese).reduce((sum, count) => sum + count, 0);
  if (professionTotal) {
    barChart(id("profese-chart"), data.profese, professionTotal);
    id("sec-profese").hidden = false;
  }
  renderFacts(data.jazyk);
  initSearch(data.ulice);
  initQuiz(data.ulice, data.kviz_dalsi_nazvy, data.srovnani_ruian);
  for (const section of ["kategorie", "gender", "jazyk", "hledani"]) {
    id("sec-" + section).hidden = false;
  }
}

init(window.ULICE_DATA);
