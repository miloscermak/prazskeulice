const KAT_NAZVY = {
  osoba: "osobnosti", svaty_cirkev: "světci a církev", obec_cz: "česká města a obce",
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

function renderGender(genders) {
  const men = genders["muž"] ?? 0;
  const women = genders["žena"] ?? 0;
  const unknown = genders["neznámé"] ?? 0;
  const known = men + women;
  id("g-muzi").textContent = fmt(men);
  id("g-zeny").textContent = fmt(women);
  const notes = [];
  if (known) {
    id("g-muzi-pct").textContent = percent(men, known);
    id("g-zeny-pct").textContent = percent(women, known);
    notes.push("Podíly počítáme z ulic se známým pohlavím osoby.");
  }
  if (women) {
    notes.push("Na jednu ulici po ženě připadá " + decimal(men / women) + " ulic po mužích.");
  }
  if (unknown) {
    notes.push("U dalších " + fmt(unknown) + " ulic pohlaví v datech chybí nebo je nejasné.");
  }
  id("g-note").textContent = notes.join(" ");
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

    names ??= streets.map(street => searchKey(street.n));
    const exact = [], starts = [], other = [];
    let count = 0;
    for (const [index, name] of names.entries()) {
      if (!name.includes(term)) continue;
      count++;
      const group = name === term ? exact : name.startsWith(term) ? starts : other;
      if (group.length < limit) group.push(streets[index]);
    }
    const hits = [...exact, ...starts, ...other].slice(0, limit);
    status.textContent = count
      ? "Zobrazeno " + fmt(hits.length) + " z " + fmt(count) + " výsledků."
      : "V datech jsme takový název nenašli.";
    for (const street of hits) {
      const hit = element("div", "hit");
      hit.append(element("span", "sign", street.n), element("span", "kat", categoryName(street.k)));
      if (street.v) hit.append(element("span", "meta", street.v));
      out.append(hit);
    }
  });
}

function initQuiz(streets) {
  const nameKey = name => name.normalize("NFC").toLowerCase();
  const realNames = new Set(streets.map(street => nameKey(street.n)));
  const fakeStreets = FEJKY.filter(name => !realNames.has(nameKey(name))).map(name => ({ n: name }));
  if (!fakeStreets.length) return;

  const sign = id("kviz-nazev");
  const feedback = id("kviz-feedback");
  const real = id("btn-real");
  const fake = id("btn-fake");
  const next = id("btn-dalsi");
  let street, isFake, answered, correct = 0, total = 0;

  function question(moveFocus = false) {
    isFake = Math.random() < 0.5;
    const pool = isFake ? fakeStreets : streets;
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
  renderGender(data.pohlavi);
  const professionTotal = Object.values(data.profese).reduce((sum, count) => sum + count, 0);
  if (professionTotal) {
    barChart(id("profese-chart"), data.profese, professionTotal);
    id("sec-profese").hidden = false;
  }
  renderFacts(data.jazyk);
  initSearch(data.ulice);
  initQuiz(data.ulice);
  for (const section of ["kategorie", "gender", "jazyk", "hledani"]) {
    id("sec-" + section).hidden = false;
  }
}

init(window.ULICE_DATA);
