// Sdílecí kartička ulice: obrázek 1080 × 1080 vykreslený přímo v prohlížeči, bez serveru.
// Původ názvu na ni dáváme jen tam, kde je doložený. Odhad modelu se na kartičce nešíří.

const CARD_SIZE = 1080;
const CARD_PREPOSITIONS = new Set(("bez do k ke ku kolem kol mezi mimo na nad nade naproti o od ode okolo po pod pode podle "
  + "pro proti před přede přes při s se skrz u v ve vedle vůči z za ze").split(" "));
// Pořadí je stejné jako při výpočtu statistik, aby čísla seděla
const CARD_SUFFIXES = ["ova", "ská", "cká", "ní", "ná", "ého", "ých"];
const cardNumber = new Intl.NumberFormat("cs-CZ").format;

const isDocumented = street => street.z === "wikidata" || street.z === "revize";

// Zajímavosti, které jdou spočítat ze samotného názvu, takže v nich model nemá co splést
function cardFacts(street, data) {
  const name = street.n;
  const facts = [];
  const letter = name.toLowerCase().startsWith("ch") ? "Ch" : name[0].toUpperCase();
  const letterCount = data.jazyk.pismena[letter];
  if (letterCount > 1) facts.push("Na písmeno " + letter + " začíná v Praze " + cardNumber(letterCount) + " názvů ulic a prostranství.");

  const words = name.toLowerCase().split(/\s+/);
  if (words.length > 1 && CARD_PREPOSITIONS.has(words[0])) {
    facts.push("Předložkou začíná v Praze " + cardNumber(data.jazyk.predlozkove) + " názvů. Tenhle je jedním z nich.");
  }

  const suffix = CARD_SUFFIXES.find(ending => words.at(-1).endsWith(ending));
  const suffixCount = suffix && data.jazyk.pripony["-" + suffix];
  if (suffixCount) facts.push("Na „-" + suffix + "“ končí v Praze " + cardNumber(suffixCount) + " názvů.");

  const longer = data.ulice.filter(other => other.n.length > name.length).length;
  const shorter = data.ulice.filter(other => other.n.length < name.length).length;
  const length = name.length + (name.length >= 2 && name.length <= 4 ? " znaky" : " znaků");
  // „Jen“ píšeme, až když je název opravdu mezi krajními
  const only = count => (count < data.celkem * 0.1 ? "jen " : "") + cardNumber(count);
  if (longer === 0) facts.push("Delší název v Praze nenajdeš: má " + length + " i s mezerami.");
  else if (shorter === 0) facts.push("Kratší název v Praze nenajdeš: má jen " + length + ".");
  else if (longer < shorter) facts.push("Název má " + length + ". Delší jich má " + only(longer) + " z " + cardNumber(data.celkem) + " pražských názvů.");
  else facts.push("Název má " + length + ". Kratší jich má " + only(shorter) + " z " + cardNumber(data.celkem) + " pražských názvů.");

  if (isDocumented(street) && data.kategorie[street.k] > 1 && typeof categoryName === "function") {
    facts.push("Do kategorie „" + categoryName(street.k) + "“ řadíme " + cardNumber(data.kategorie[street.k]) + " pražských názvů.");
  }
  return facts;
}

// Náhodný výběr bez opakování
function pickRandom(items, count) {
  const pool = [...items];
  const picked = [];
  while (pool.length && picked.length < count) picked.push(pool.splice(Math.floor(Math.random() * pool.length), 1)[0]);
  return picked;
}

function wrapText(context, text, maxWidth) {
  const lines = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    const candidate = line ? line + " " + word : word;
    if (line && context.measureText(candidate).width > maxWidth) {
      lines.push(line);
      line = word;
    } else {
      line = candidate;
    }
  }
  if (line) lines.push(line);
  return lines;
}

// Největší písmo, se kterým se text vejde na daný počet řádků
function fitText(context, text, maxWidth, maxLines, sizes, fontOf) {
  for (const size of sizes) {
    context.font = fontOf(size);
    const lines = wrapText(context, text, maxWidth);
    const fits = lines.length <= maxLines && lines.every(line => context.measureText(line).width <= maxWidth);
    if (fits || size === sizes.at(-1)) return { size, lines: lines.slice(0, maxLines) };
  }
}

function roundedRect(context, x, y, width, height, radius) {
  context.beginPath();
  context.roundRect(x, y, width, height, radius);
}

async function drawCard(street, data) {
  // Bez načtených písem by plátno kreslilo náhradním fontem
  await Promise.all(["600 80px Oswald", "400 30px Oswald", "400 36px 'IBM Plex Sans'", "600 36px 'IBM Plex Sans'", "400 26px 'IBM Plex Mono'"]
    .map(font => document.fonts.load(font).catch(() => null)));

  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = CARD_SIZE;
  const context = canvas.getContext("2d");
  const margin = 80;
  const width = CARD_SIZE - 2 * margin;

  context.fillStyle = "#EDE8DD";
  context.fillRect(0, 0, CARD_SIZE, CARD_SIZE);

  // Záhlaví
  context.textBaseline = "alphabetic";
  context.textAlign = "center";
  context.fillStyle = "#6b6355";
  context.font = "500 24px 'IBM Plex Mono', monospace";
  context.letterSpacing = "5px";
  context.fillText("PRAŽSKÉ ULICE V ČÍSLECH", CARD_SIZE / 2, 92);

  // Smaltovaná cedule s názvem
  context.letterSpacing = "4px";
  const title = fitText(context, street.n.toUpperCase(), width - 130, 3, [124, 108, 94, 82, 70, 60, 52, 44],
    size => "600 " + size + "px Oswald, sans-serif");
  const lineHeight = title.size * 1.18;
  const signTop = 140;
  const signHeight = 120 + title.lines.length * lineHeight + 56;

  context.save();
  context.shadowColor = "rgba(38,34,28,.32)";
  context.shadowBlur = 26;
  context.shadowOffsetY = 8;
  roundedRect(context, margin, signTop, width, signHeight, 16);
  context.fillStyle = "#fff";
  context.fill();
  context.restore();
  const enamel = context.createLinearGradient(margin, signTop, margin + width, signTop + signHeight);
  enamel.addColorStop(0, "#AF1E2A");
  enamel.addColorStop(1, "#8C1622");
  roundedRect(context, margin + 8, signTop + 8, width - 16, signHeight - 16, 10);
  context.fillStyle = enamel;
  context.fill();

  context.fillStyle = "rgba(255,255,255,.85)";
  context.font = "400 28px Oswald, sans-serif";
  context.letterSpacing = "9px";
  context.fillText("HLAVNÍ MĚSTO PRAHA", CARD_SIZE / 2, signTop + 84);
  context.fillStyle = "#fff";
  context.font = "600 " + title.size + "px Oswald, sans-serif";
  context.letterSpacing = "4px";
  title.lines.forEach((line, index) => {
    context.fillText(line, CARD_SIZE / 2, signTop + 120 + title.size * 0.92 + index * lineHeight);
  });

  // Text pod cedulí
  context.textAlign = "left";
  context.letterSpacing = "0px";
  let y = signTop + signHeight + 84;
  const documented = isDocumented(street) && street.v;

  const label = text => {
    context.fillStyle = "#8C1622";
    context.font = "500 24px Oswald, sans-serif";
    context.letterSpacing = "3px";
    context.fillText(text.toUpperCase(), margin, y);
    context.letterSpacing = "0px";
    y += 50;
  };
  const paragraph = (text, weight, size, maxLines) => {
    context.fillStyle = "#26221c";
    context.font = weight + " " + size + "px 'IBM Plex Sans', sans-serif";
    const lines = wrapText(context, text, width).slice(0, maxLines);
    for (const line of lines) {
      context.fillText(line, margin, y);
      y += size * 1.36;
    }
  };

  if (documented) {
    label(street.z === "wikidata" ? "Původ názvu · podle Wikidat" : "Původ názvu · doloženo zdrojem");
    paragraph(street.v, 600, 42, 2);
    y += 44;
  }

  // Zajímavosti v náhodném pořadí, tolik, kolik se jich vejde nad patičku (nejvýš tři)
  const bottom = CARD_SIZE - 150;
  label("Z čísel");
  let drawn = 0;
  for (const fact of pickRandom(cardFacts(street, data), 3)) {
    context.font = "400 36px 'IBM Plex Sans', sans-serif";
    const height = Math.min(3, wrapText(context, fact, width).length) * 36 * 1.36;
    if (drawn && y + 18 + height > bottom) break;
    if (drawn) y += 18;
    paragraph(fact, 400, 36, 3);
    drawn++;
  }

  // Patička
  context.strokeStyle = "#d8d2c4";
  context.lineWidth = 2;
  context.beginPath();
  context.moveTo(margin, CARD_SIZE - 118);
  context.lineTo(CARD_SIZE - margin, CARD_SIZE - 118);
  context.stroke();
  context.fillStyle = "#26221c";
  context.font = "500 28px 'IBM Plex Mono', monospace";
  context.fillText("ulice.inspiruj.se", margin, CARD_SIZE - 66);
  context.textAlign = "right";
  context.fillStyle = "#6b6355";
  context.font = "400 24px 'IBM Plex Mono', monospace";
  context.fillText("Najdi si tu svoji", CARD_SIZE - margin, CARD_SIZE - 66);

  return canvas;
}

const cardFileName = street => "ulice-" + street.n.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "")
  .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") + ".png";

// Tlačítko pod výsledkem hledání. Kartička se kreslí až po kliknutí.
function shareControls(street, data) {
  const wrap = document.createElement("div");
  wrap.className = "share";
  const open = document.createElement("button");
  open.type = "button";
  open.className = "action-button share-open";
  open.textContent = "Kartička ke sdílení";
  const panel = document.createElement("div");
  panel.className = "share-panel";
  panel.hidden = true;
  wrap.append(open, panel);

  open.addEventListener("click", async () => {
    open.disabled = true;
    try {
      const canvas = await drawCard(street, data);
      const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
      const file = new File([blob], cardFileName(street), { type: "image/png" });
      const image = document.createElement("img");
      image.src = URL.createObjectURL(blob);
      image.alt = "Kartička ulice " + street.n;
      image.width = image.height = CARD_SIZE;

      const actions = document.createElement("div");
      actions.className = "share-actions";
      const pageUrl = "https://ulice.inspiruj.se/?ulice=" + encodeURIComponent(street.n);
      // Systémové sdílení se soubory umí hlavně telefony, jinde zůstane stažení
      if (navigator.canShare?.({ files: [file] })) {
        const share = document.createElement("button");
        share.type = "button";
        share.className = "action-button";
        share.textContent = "Sdílet";
        share.addEventListener("click", () => {
          navigator.share({ files: [file], title: street.n, text: "Moje ulice v číslech: " + pageUrl }).catch(() => {});
        });
        actions.append(share);
      }
      const download = document.createElement("a");
      download.className = "action-button";
      download.href = image.src;
      download.download = file.name;
      download.textContent = "Stáhnout obrázek";
      actions.append(download);

      panel.replaceChildren(image, actions);
      panel.hidden = false;
      open.textContent = "Jiná zajímavost";
    } catch {
      panel.textContent = "Kartičku se nepodařilo vykreslit.";
      panel.hidden = false;
    }
    open.disabled = false;
  });
  return wrap;
}
