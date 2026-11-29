from collections import defaultdict
from unicodedata import normalize


def key(name):
    return " ".join(normalize("NFC", name).casefold().split())


def porovnej_ruian(snapshot, ruian, codes):
    registry = ruian["ulice"]
    linked = defaultdict(list)
    variants, renamed, unmatched, ambiguous = [], [], [], []
    for street in snapshot:
        qid, name = street["qid"], street["nazev"]
        options = codes.get(qid, [])
        if len(options) != 1:
            target = ambiguous if options else unmatched
            target.append({"qid": qid, "nazev": name, "kody": options})
            continue
        code = options[0]
        official = registry.get(code)
        if not official:
            unmatched.append({"qid": qid, "nazev": name, "kody": options})
            continue
        linked[code].append(qid)
        if name != official:
            target = variants if key(name) == key(official) else renamed
            target.append({"kod": code, "qid": qid, "wikidata": name, "ruian": official})

    missing = {code: name for code, name in registry.items() if code not in linked}
    duplicates = {code: ids for code, ids in linked.items() if len(ids) > 1}
    summary = {
        "datum": ruian["datum"],
        "ruian": len(registry),
        "shody_kodu": len(linked),
        "jen_v_ruian": len(missing),
        "bez_shody": len(unmatched),
        "sporne_kody": len(ambiguous),
        "rozdilny_zapis": len(variants),
        "rozdilny_nazev": len(renamed),
        "vice_zaznamu_pro_kod": len(duplicates),
    }
    return summary, {
        "jen_v_ruian": missing,
        "bez_shody": unmatched,
        "sporne_kody": ambiguous,
        "rozdilny_zapis": variants,
        "rozdilny_nazev": renamed,
        "vice_zaznamu_pro_kod": duplicates,
    }
